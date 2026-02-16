from pathlib import Path

from sqlalchemy import select

from app.config import ADMIN_IDS
from app.database.db import SessionLocal
from app.database.models import Receipt, User, Category


async def get_or_create_user(telegram_id: int, username: str | None) -> User:
    async with SessionLocal() as session:
        result = await session.execute(select(User).where(User.telegram_id == telegram_id))
        user = result.scalar_one_or_none()
        if user:
            return user
        role = "admin" if telegram_id in ADMIN_IDS else "user"
        user = User(telegram_id=telegram_id, username=username, role=role)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        return user


async def get_active_categories():
    async with SessionLocal() as session:
        result = await session.execute(
            select(Category).where(Category.is_active == True)
        )
        return result.scalars().all()


async def get_category_by_id(category_id: int) -> Category | None:
    async with SessionLocal() as session:
        result = await session.execute(
            select(Category).where(Category.id == category_id, Category.is_active == True)
        )
        return result.scalar_one_or_none()


async def get_category_by_name(name: str) -> Category | None:
    async with SessionLocal() as session:
        result = await session.execute(
            select(Category).where(Category.name == name, Category.is_active == True)
        )
        return result.scalar_one_or_none()


async def save_receipt(user_id: int, category_id: int, file_path: str) -> Receipt:
    async with SessionLocal() as session:
        receipt = Receipt(user_id=user_id, category_id=category_id, file_path=file_path)
        session.add(receipt)
        await session.commit()
        await session.refresh(receipt)
        return receipt


def ensure_media_dir():
    Path("media").mkdir(exist_ok=True)
