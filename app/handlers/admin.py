from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.filters import Command

from sqlalchemy import select

from app.states import AdminState
from app.services.auth import is_admin
from app.services.export_queue import create_export_job
from app.services.user_roles import set_user_role, get_user_by_telegram_id, get_user_by_username
from app.database.db import SessionLocal
from app.database.models import Category, User
from app.keyboards.admin_kb import get_admin_main, get_categories_manage_keyboard

router = Router()


async def admin_check(message: Message) -> bool:
    if not await is_admin(message.from_user.id):
        await message.answer("У вас нет доступа.")
        return False
    return True


@router.message(Command("start") | Command("admin"))
async def admin_panel(message: Message):
    if not await admin_check(message):
        return
    await message.answer("Админ-панель:", reply_markup=get_admin_main())


@router.callback_query(F.data == "admin_back")
async def admin_back(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("Нет доступа")
        return
    await callback.message.edit_text("Админ-панель:", reply_markup=get_admin_main())
    await callback.answer()


@router.callback_query(F.data == "admin_categories")
async def admin_categories(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("Нет доступа")
        return

    async with SessionLocal() as session:
        result = await session.execute(select(Category).order_by(Category.id))
        categories = result.scalars().all()

    await callback.message.edit_text(
        "Управление категориями:",
        reply_markup=get_categories_manage_keyboard(categories),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("admin_cat_"))
async def admin_toggle_category(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("Нет доступа")
        return

    category_id = int(callback.data.split("_")[-1])
    async with SessionLocal() as session:
        result = await session.execute(select(Category).where(Category.id == category_id))
        cat = result.scalar_one_or_none()
        if cat:
            cat.is_active = not cat.is_active
            await session.commit()

    async with SessionLocal() as session:
        result = await session.execute(select(Category).order_by(Category.id))
        categories = result.scalars().all()

    await callback.message.edit_text(
        "Управление категориями:",
        reply_markup=get_categories_manage_keyboard(categories),
    )
    await callback.answer("Категория обновлена")


@router.callback_query(F.data == "admin_add_category")
async def admin_add_category_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("Нет доступа")
        return
    await callback.message.answer("Введите название новой категории:")
    await state.set_state(AdminState.waiting_for_category_name)
    await callback.answer()


@router.message(AdminState.waiting_for_category_name, F.text)
async def admin_add_category_handler(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return

    name = message.text.strip()
    async with SessionLocal() as session:
        cat = Category(name=name, is_active=True)
        session.add(cat)
        await session.commit()

    await message.answer(f"Категория «{name}» добавлена.")
    await state.clear()


@router.callback_query(F.data == "admin_export")
async def admin_export(callback: CallbackQuery):
    if not await is_admin(callback.from_user.id):
        await callback.answer("Нет доступа")
        return

    await create_export_job(admin_telegram_id=callback.from_user.id)
    await callback.message.answer(
        "Запрос на выгрузку принят. Excel будет сформирован воркером и отправлен вам в течение минуты."
    )
    await callback.answer("Запрос отправлен")


@router.callback_query(F.data == "admin_grant_role")
async def admin_grant_role_start(callback: CallbackQuery, state: FSMContext):
    if not await is_admin(callback.from_user.id):
        await callback.answer("Нет доступа")
        return
    await callback.message.answer(
        "Введите Telegram ID пользователя или @username, которого нужно сделать администратором:"
    )
    await state.set_state(AdminState.waiting_for_grant_admin)
    await callback.answer()


@router.message(AdminState.waiting_for_grant_admin, F.text)
async def admin_grant_role_handler(message: Message, state: FSMContext):
    if not await is_admin(message.from_user.id):
        return

    raw = message.text.strip()

    if raw.startswith("@"):
        user = await get_user_by_username(raw.lstrip("@"))
    else:
        try:
            telegram_id = int(raw)
            user = await get_user_by_telegram_id(telegram_id)
        except ValueError:
            await message.answer("Некорректный формат. Введите Telegram ID (число) или @username.")
            await state.clear()
            return

    if not user:
        await message.answer("Пользователь не найден. Он должен сначала написать /start в пользовательском боте.")
        await state.clear()
        return

    await set_user_role(user.telegram_id, "admin")
    await message.answer(f"Пользователь {user.username or user.telegram_id} назначен администратором.")
    await state.clear()
