import datetime

from aiogram import Router, F
from aiogram.types import CallbackQuery, Message

from .start import USER_SESSIONS
from ..api_client import get_medicine_by_barcode, search_medicines, get_movements, get_service_token
from ..keyboards import medicine_actions_kb

router = Router()

LAST_MEDICINE = {}


def is_linked(telegram_id: int) -> bool:
    return telegram_id in USER_SESSIONS


@router.message(F.text.regexp(r'^\d+$'))
async def handle_barcode(message: Message):
    telegram_id = message.from_user.id

    if not is_linked(telegram_id):
        await message.answer("Avval /start orqali botga bog'laning.")
        return

    barcode = message.text.strip()

    if not (8 <= len(barcode) <= 32):
        await message.answer("Bu shtrix kodga o'xshamaydi")
        return

    token = await get_service_token()
    response = await get_medicine_by_barcode(barcode, token)

    if response.status_code == 404:
        await message.answer("Bunday shtrix kod bazada yo'q. Administratorga murojaat qiling")
        return

    if response.status_code != 200:
        await message.answer("Server javob bermayapti, birozdan keyin urinib ko'ring")
        return

    data = response.json()
    LAST_MEDICINE[telegram_id] = data['id']

    text = (
        f"{data['name']}\n"
        f"Ishlab chiqaruvchi: {data['manufacturer']}\n"
        f"Umumiy qoldiq: {data['umumiy_qoldiq']} {data['unit']}\n\n"
    )

    today = datetime.date.today()

    for batch in data.get('partiyalar', []):
        yaroqlilik = datetime.date.fromisoformat(batch['yaroqlilik_sanasi'])
        qolgan_kun = (yaroqlilik - today).days

        if qolgan_kun < 0:
            belgi = "MUDDATI O'TGAN"
        elif qolgan_kun < 30:
            belgi = "⚠️"
        else:
            belgi = ""

        text += (
            f"{belgi} Partiya: {batch['partiya_raqami']} | "
            f"Qoldiq: {batch['qoldiq']} | "
            f"Narx: {batch['sotuv_narxi']} | "
            f"Muddat: {batch['yaroqlilik_sanasi']}\n"
        )

    await message.answer(text, reply_markup=medicine_actions_kb())


@router.callback_query(F.data == 'tarix')
async def show_history(callback: CallbackQuery):
    telegram_id = callback.from_user.id

    if telegram_id not in LAST_MEDICINE:
        await callback.message.answer("Avval shtrix kod yoki dori nomini yuboring")
        await callback.answer()
        return

    medicine_id = LAST_MEDICINE[telegram_id]
    token = await get_service_token()
    response = await get_movements(medicine_id, token)

    if response.status_code != 200:
        await callback.message.answer("Server javob bermayapti")
        await callback.answer()
        return

    items = response.json().get('results', [])

    if not items:
        await callback.message.answer("Bu dori bo'yicha harakatlar topilmadi")
        await callback.answer()
        return

    text = "Harakatlar tarixi\n\n"
    for item in items[:20]:
        text += f"{item['sana']} | {item['turi']} | {item['partiya_raqami']} | {item['miqdor']}\n"

    await callback.message.answer(text)
    await callback.answer()


@router.message(F.text & ~F.text.startswith('/'))
async def handle_search_by_name(message: Message):
    telegram_id = message.from_user.id

    if not is_linked(telegram_id):
        return

    query = message.text.strip()
    token = await get_service_token()

    response = await search_medicines(query, token)

    if response.status_code != 200:
        await message.answer("Server javob bermayapti")
        return

    results = response.json().get('results', [])

    if not results:
        await message.answer("Hech narsa topilmadi")
        return

    text = "Topilgan dorilar\n\n"
    for m in results[:10]:
        text += f"{m['name']} | {m['barcode']}\n"

    await message.answer(text)