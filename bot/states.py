from aiogram.fsm.state import State, StatesGroup


class LinkState(StatesGroup):
    kod = State()


class ChiqimState(StatesGroup):
    dori = State()
    partiya = State()
    miqdor = State()
    sabab = State()
    izoh = State()
    tasdiq = State()