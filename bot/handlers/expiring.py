from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton

from ..api_client import get_expiring, get_service_token
from ..keyboards import expiring_days_kb, writeoff_batches_kb
from ..states import ChiqimState
from .barcode import is_linked
from .start import USER_SESSIONS

router = Router()

EXPIRING_CACHE = {}
PAGE_SIZE = 10


def build_page_kb(days: int, page: int, total_pages: int) -> InlineKeyboardMarkup:
    buttons = []
    row = []
    if page > 0:
        row.append(InlineKeyboardButton(text='Oldingi', callback_data=f'page_{days}_{page - 1}'))
    if page < total_pages - 1:
        row.append(InlineKeyboardButton(text='Keyingi', callback_data=f'page_{days}_{page + 1}'))
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def render_page(items: list, days: int, page: int) -> str:
    start = page * PAGE_SIZE
    end = start + PAGE_SIZE
    chunk = items[start:end]

    text = f"Muddati tugayotgan partiyalar ({days} kun):\n\n"
    for item in chunk:
        text += (
            f"{item['dori']} | {item['partiya_raqami']} | "
            f"qoldiq: {item['qoldiq']} | {item['yaroqlilik_sanasi']} "
            f"({item['qolgan_kun']} kun qoldi)\n"
        )
    return text


@router.message(F.text == 'Muddati tugayotganlar')
async def ask_days(message: Message):
    if not is_linked(message.from_user.id):
        await message.answer("Avval /start orqali botga bog'laning.")
        return
    await message.answer("Muddat oralig'ini tanlang:", reply_markup=expiring_days_kb())


@router.callback_query(F.data.startswith('days_'))
async def show_expiring(callback: CallbackQuery):
    days = int(callback.data.replace('days_', ''))
    token = await get_service_token()
    response = await get_expiring(days, token)

    if response.status_code != 200:
        await callback.message.answer("Server javob bermayapti.")
        await callback.answer()
        return

    items = response.json().get('results', [])

    if not items:
        await callback.message.answer(f"Yaqin {days} kunda muddati tugaydigan dori yo'q.")
        await callback.answer()
        return

    EXPIRING_CACHE[callback.from_user.id] = items
    total_pages = (len(items) + PAGE_SIZE - 1) // PAGE_SIZE

    text = render_page(items, days, 0)
    kb = build_page_kb(days, 0, total_pages)

    await callback.message.answer(text, reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith('page_'))
async def show_page(callback: CallbackQuery):
    _, days_str, page_str = callback.data.split('_')
    days = int(days_str)
    page = int(page_str)

    items = EXPIRING_CACHE.get(callback.from_user.id, [])

    if not items:
        await callback.answer("Ma'lumot topilmadi.")
        return

    total_pages = (len(items) + PAGE_SIZE - 1) // PAGE_SIZE
    text = render_page(items, days, page)
    kb = build_page_kb(days, page, total_pages)

    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer()


@router.message(F.text == 'Hisobot')
async def show_summary(message: Message):
    import httpx
    from ..config import API_BASE_URL

    telegram_id = message.from_user.id

    if not is_linked(telegram_id):
        await message.answer("Avval /start orqali botga bog'laning.")
        return

    if USER_SESSIONS[telegram_id]['role'] != 'admin':
        await message.answer("Bu buyruq faqat administrator uchun.")
        return

    token = await get_service_token()
    headers = {'Authorization': f'Bearer {token}'}

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(f'{API_BASE_URL}/reports/summary/', headers=headers)

    if response.status_code != 200:
        await message.answer("Server javob bermayapti.")
        return

    data = response.json()
    text = (
        f"Umumiy hisobot\n\n"
        f"Dorilar soni: {data['dorilar_soni']}\n"
        f"Ombor qiymati: {data['ombor_qiymati']}\n"
        f"Muddati yaqinlar soni: {data['muddat_yaqinlar_soni']}"
    )
    await message.answer(text)

@router.callback_query(F.data == 'ertalabki_batafsil')
async def ertalabki_detail(callback: CallbackQuery):
    telegram_id = callback.from_user.id

    if not is_linked(telegram_id) or USER_SESSIONS[telegram_id]['role'] != 'admin':
        await callback.answer("Ruxsat yo'q", show_alert=True)
        return

    token = await get_service_token()
    response = await get_expiring(30, token)

    if response.status_code != 200:
        await callback.message.answer("Server javob bermayapti.")
        await callback.answer()
        return

    items = response.json().get('results', [])

    if not items:
        await callback.message.answer("Yaqin 30 kunda muddati tugaydigan dori yo'q.")
        await callback.answer()
        return

    EXPIRING_CACHE[telegram_id] = items
    total_pages = (len(items) + PAGE_SIZE - 1) // PAGE_SIZE

    text = render_page(items, 30, 0)
    kb = build_page_kb(30, 0, total_pages)

    await callback.message.answer(text, reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data == 'ertalabki_hisobdan_chiqarish')
async def ertalabki_writeoff_start(callback: CallbackQuery):
    telegram_id = callback.from_user.id

    if not is_linked(telegram_id) or USER_SESSIONS[telegram_id]['role'] != 'admin':
        await callback.answer("Ruxsat yo'q", show_alert=True)
        return

    token = await get_service_token()
    response = await get_expiring(30, token)

    if response.status_code != 200:
        await callback.message.answer("Server javob bermayapti.")
        await callback.answer()
        return

    items = response.json().get('results', [])

    if not items:
        await callback.message.answer("Hisobdan chiqarish uchun partiya topilmadi.")
        await callback.answer()
        return

    await callback.message.answer(
        "Hisobdan chiqariladigan partiyani tanlang", reply_markup=writeoff_batches_kb(items)
    )
    await callback.answer()


@router.callback_query(F.data.startswith('writeoff_'))
async def choose_writeoff_batch(callback: CallbackQuery, state: FSMContext):
    batch_id = int(callback.data.replace('writeoff_', ''))
    await state.update_data(partiya_id=batch_id, sabab='yaroqsiz')
    await state.set_state(ChiqimState.miqdor)
    await callback.message.answer("Miqdorni kiriting")
    await callback.answer()
