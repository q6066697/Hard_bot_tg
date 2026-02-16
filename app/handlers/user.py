import uuid
from pathlib import Path

from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command

from app.states import ReceiptState
from app.services.receipts import (
    get_or_create_user,
    get_active_categories,
    get_category_by_id,
    save_receipt,
    get_category_by_name,
    ensure_media_dir,
)
from app.keyboards.user_kb import get_categories_keyboard, get_main_menu

router = Router()


@router.message(Command("start"))
async def start_handler(message: Message):
    user = await get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    await message.answer(
        "Добро пожаловать! Отправьте чек в формате PNG.",
        reply_markup=get_main_menu(),
    )


@router.callback_query(F.data == "upload_receipt")
async def upload_receipt_callback(callback: CallbackQuery, state: FSMContext):
    categories = await get_active_categories()
    if not categories:
        await callback.message.answer("Нет активных категорий. Обратитесь к администратору.")
        await callback.answer()
        return
    await callback.message.answer("Отправьте чек (фото в формате PNG):")
    await state.set_state(ReceiptState.waiting_for_photo)
    await callback.answer()


@router.message(F.photo, ReceiptState.waiting_for_photo)
async def handle_photo(message: Message, state: FSMContext):
    photo = message.photo[-1]
    ensure_media_dir()

    file = await message.bot.get_file(photo.file_id)
    unique_name = f"{uuid.uuid4().hex}.png"
    file_path = f"media/{unique_name}"
    await message.bot.download_file(file.file_path, file_path)

    await state.update_data(photo_path=file_path)
    categories = await get_active_categories()
    await message.answer(
        "Выберите категорию:",
        reply_markup=get_categories_keyboard(categories),
    )
    await state.set_state(ReceiptState.waiting_for_category)


@router.callback_query(F.data.startswith("cat_"), ReceiptState.waiting_for_category)
async def handle_category_callback(callback: CallbackQuery, state: FSMContext):
    category_id = int(callback.data.split("_")[1])
    category = await get_category_by_id(category_id)
    if not category:
        await callback.message.answer("Категория недоступна. Выберите другую.")
        await callback.answer()
        return

    data = await state.get_data()
    photo_path = data.get("photo_path")

    if not photo_path:
        await callback.message.answer("Ошибка: фото не найдено. Попробуйте снова.")
        await state.clear()
        await callback.answer()
        return

    user = await get_or_create_user(
        telegram_id=callback.from_user.id,
        username=callback.from_user.username,
    )
    await save_receipt(user_id=user.id, category_id=category_id, file_path=photo_path)

    await callback.message.answer("Чек сохранён.")
    await state.clear()
    await callback.answer()


@router.message(ReceiptState.waiting_for_category, F.text)
async def handle_category_text(message: Message, state: FSMContext):
    category_name = message.text.strip()
    category = await get_category_by_name(category_name)

    if not category:
        await message.answer("Категория не найдена. Выберите из списка ниже или введите правильное название.")
        categories = await get_active_categories()
        await message.answer("Доступные категории:", reply_markup=get_categories_keyboard(categories))
        return

    data = await state.get_data()
    photo_path = data.get("photo_path")

    if not photo_path:
        await message.answer("Ошибка: фото не найдено. Попробуйте снова.")
        await state.clear()
        return

    user = await get_or_create_user(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
    )
    await save_receipt(user_id=user.id, category_id=category.id, file_path=photo_path)

    await message.answer("Чек сохранён.")
    await state.clear()
