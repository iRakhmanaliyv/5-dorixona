from aiogram.types import (
    InlineKeyboardMarkup, InlineKeyboardButton,
    ReplyKeyboardMarkup, KeyboardButton,
)


def main_menu(role: str) -> ReplyKeyboardMarkup:
    buttons = [[KeyboardButton(text='Muddati tugayotganlar')]]
    if role == 'admin':
        buttons.append([KeyboardButton(text='Hisobot')])
    return ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True)


def medicine_actions_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text='Chiqim qilish', callback_data='chiqim_start')],
        [InlineKeyboardButton(text='Harakatlar tarixi', callback_data='tarix')],
        [InlineKeyboardButton(text='Yopish', callback_data='yopish')],
    ])


def batches_kb(batches: list) -> InlineKeyboardMarkup:
    rows = []
    for b in batches:
        text = f"{b['partiya_raqami']} | qoldiq: {b['qoldiq']} | {b['yaroqlilik_sanasi']}"
        rows.append([InlineKeyboardButton(text=text, callback_data=f"batch_{b['id']}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def sabab_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text='Sotuv', callback_data='sabab_sotuv')],
        [InlineKeyboardButton(text='Qaytarish', callback_data='sabab_qaytarish')],
        [InlineKeyboardButton(text='Yaroqsiz', callback_data='sabab_yaroqsiz')],
    ])


def tasdiq_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text='Tasdiqlash', callback_data='tasdiqlash')],
        [InlineKeyboardButton(text='Bekor qilish', callback_data='bekor')],
    ])


def expiring_days_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text='7 kun', callback_data='days_7'),
            InlineKeyboardButton(text='30 kun', callback_data='days_30'),
            InlineKeyboardButton(text='90 kun', callback_data='days_90'),
        ]
    ])


def writeoff_batches_kb(batches: list) -> InlineKeyboardMarkup:
    rows = []
    for b in batches:
        text = f"{b['dori']} | {b['partiya_raqami']} | qoldiq: {b['qoldiq']}"
        rows.append([InlineKeyboardButton(text=text, callback_data=f"writeoff_{b['id']}")])
    return InlineKeyboardMarkup(inline_keyboard=rows)
 3