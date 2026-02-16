from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_admin_main() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📋 Категории", callback_data="admin_categories")],
        [InlineKeyboardButton(text="📤 Выгрузить Excel", callback_data="admin_export")],
        [InlineKeyboardButton(text="👤 Назначить админа", callback_data="admin_grant_role")],
    ])


def get_categories_manage_keyboard(categories: list) -> InlineKeyboardMarkup:
    buttons = []
    for cat in categories:
        status = "✅" if cat.is_active else "❌"
        buttons.append([
            InlineKeyboardButton(text=f"{status} {cat.name}", callback_data=f"admin_cat_{cat.id}"),
        ])
    buttons.append([InlineKeyboardButton(text="➕ Добавить категорию", callback_data="admin_add_category")])
    buttons.append([InlineKeyboardButton(text="« Назад", callback_data="admin_back")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
