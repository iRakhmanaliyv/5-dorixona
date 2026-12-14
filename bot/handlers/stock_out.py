import datetime

from aiogram import Router, F
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from ..states import ChiqimState
from ..api_client import get_batches, create_stock_out, get_service_token, get_batch_detail
from ..keyboards import batches_kb, sabab_kb, tasdiq_kb
from .barcode import LAST_MEDICINE, is_linked

router = Router()


@router.callback_query(F.data == 'chiqim_start')
async def start_chiqim(callback: CallbackQuery, state: FSMContext):
    telegram_id = callback.from_user.id

    if telegram_id not in LAST_MEDICINE:
        await callback.message.answer("Avval shtrix kod yoki dori nomini yuboring")
        await callback.answer()
        return

    medicine_id = LAST_MEDICINE[telegram_id]
    token = await get_service_token()

    response = await get_batches(medicine_id, token)

    if response.status_code != 200:
        await callback.message.answer("Server javob bermayapti")
        await callback.answer()
        return

    data = response.json()
    items = data.get('results', data) if isinstance(data, dict) else data
    positive_batches = [b for b in items if float(b.get('qoldiq', 0) or 0) > 0]

    if not positive_batches:
        await callback.message.answer("Bu dori uchun qoldig'i bor partiya topilmadi")
        await callback.answer()
        return

    await state.update_data(medicine_id=medicine_id)
    await state.set_state(ChiqimState.partiya)
    await callback.message.answer("Partiyani tanlang", reply_markup=batches_kb(positive_batches))
    await callback.answer()


@router.callback_query(ChiqimState.partiya, F.data.startswith('batch_'))
async def choose_batch(callback: CallbackQuery, state: FSMContext):
    batch_id = int(callback.data.replace('batch_', ''))
    await state.update_data(partiya_id=batch_id)
    await state.set_state(ChiqimState.miqdor)
    await callback.message.answer("Miqdorni kiriting")
    await callback.answer()


@router.message(ChiqimState.miqdor)
async def enter_miqdor(message: Message, state: FSMContext):
    text = message.text.strip()

    if not text.replace('.', '', 1).isdigit():
        await message.answer("Iltimos faqat son kiriting")
        return

    data = await state.get_data()
    token = await get_service_token()
    batch_resp = await get_batch_detail(data['partiya_id'], token)

    if batch_resp.status_code == 200:
        joriy_qoldiq = float(batch_resp.json().get('qoldiq', 0) or 0)
        if float(text) > joriy_qoldiq:
            await message.answer(
                f"Bu partiyada {joriy_qoldiq} dona bor ko'proq yoza olmaysiz"
            )
            return

    await state.update_data(miqdor=text)

    if data.get('sabab'):
        await state.set_state(ChiqimState.izoh)
        await message.answer("Izoh kiriting")
        return

    await state.set_state(ChiqimState.sabab)
    await message.answer("Sababni tanlang", reply_markup=sabab_kb())


@router.callback_query(ChiqimState.sabab, F.data.startswith('sabab_'))
async def choose_sabab(callback: CallbackQuery, state: FSMContext):
    sabab = callback.data.replace('sabab_', '')
    await state.update_data(sabab=sabab)

    if sabab == 'yaroqsiz':
        await state.set_state(ChiqimState.izoh)
        await callback.message.answer("Izoh kiriting")
        await callback.answer()
        return

    data = await state.get_data()
    await state.set_state(ChiqimState.tasdiq)
    await callback.message.answer(
        f"Partiya {data['partiya_id']}\nMiqdor {data['miqdor']}\nSabab {sabab}\n\nTasdiqlaysizmi",
        reply_markup=tasdiq_kb()
    )
    await callback.answer()


@router.message(ChiqimState.izoh)
async def enter_izoh(message: Message, state: FSMContext):
    await state.update_data(izoh=message.text.strip())
    data = await state.get_data()
    await state.set_state(ChiqimState.tasdiq)
    await message.answer(
        f"Partiya {data['partiya_id']}\nMiqdor {data['miqdor']}\n"
        f"Sabab yaroqsiz\nIzoh {data['izoh']}\n\nTasdiqlaysizmi",
        reply_markup=tasdiq_kb()
    )


@router.callback_query(ChiqimState.tasdiq, F.data == 'tasdiqlash')
async def confirm_chiqim(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    token = await get_service_token()

    payload = {
        'partiya': data['partiya_id'],
        'miqdor': data['miqdor'],
        'sabab': data['sabab'],
        'sana': datetime.date.today().isoformat(),
        'izoh': data.get('izoh', ''),
        'manba': 'bot',
    }

    response = await create_stock_out(payload, token)

    if response.status_code == 201:
        batch_resp = await get_batch_detail(data['partiya_id'], token)
        yangi_qoldiq = batch_resp.json().get('qoldiq', '?') if batch_resp.status_code == 200 else '?'
        await callback.message.answer(
            f"Chiqim yozildi Partiyada qolgan yangi qoldiq {yangi_qoldiq} dona"
        )
    else:
        detail = response.json().get('detail', 'Xatolik yuz berdi')
        await callback.message.answer(f"{detail}\nMiqdorni qaytadan kiriting")
        await state.set_state(ChiqimState.miqdor)
        await callback.answer()
        return

    await state.clear()
    await callback.answer()


@router.callback_query(F.data == 'bekor')
async def cancel_chiqim(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.answer("Bekor qilindi")
    await callback.answer()


@router.callback_query(F.data == 'yopish')
async def close_message(callback: CallbackQuery):
    await callback.message.delete()
    await callback.answer()