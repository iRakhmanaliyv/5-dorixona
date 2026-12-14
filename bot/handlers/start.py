from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from ..states import LinkState
from ..api_client import link_account
from ..keyboards import main_menu

router = Router()

USER_SESSIONS = {}


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    telegram_id = message.from_user.id

    if telegram_id in USER_SESSIONS:
        role = USER_SESSIONS[telegram_id]['role']
        await message.answer("Siz allaqachon tizimga bog'langansiz", reply_markup=main_menu(role))
        return

    await message.answer("Assalomu alaykum Botga bog'lanish uchun administratordan olgan kodingizni yuboring")
    await state.set_state(LinkState.kod)


@router.message(LinkState.kod)
async def process_link_code(message: Message, state: FSMContext):
    code = message.text.strip()
    telegram_id = message.from_user.id

    response = await link_account(code, telegram_id)

    if response.status_code != 200:
        detail = response.json().get('detail', 'Xatolik yuz berdi')
        await message.answer(f"{detail}\nQaytadan urinib ko'ring yoki /start bosing")
        return

    data = response.json()
    role = data['role']
    full_name = data['full_name']

    USER_SESSIONS[telegram_id] = {'role': role, 'full_name': full_name}

    await message.answer(f"Xush kelibsiz {full_name} Bog'lash muvaffaqiyatli yakunlandi", reply_markup=main_menu(role))
    await state.clear()


@router.message(Command('bekor'))
async def cmd_cancel(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Amal bekor qilindi")