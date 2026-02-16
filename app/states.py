from aiogram.fsm.state import StatesGroup, State


class ReceiptState(StatesGroup):
    waiting_for_photo = State()
    waiting_for_category = State()


class AdminState(StatesGroup):
    waiting_for_category_name = State()
    waiting_for_grant_admin = State()
