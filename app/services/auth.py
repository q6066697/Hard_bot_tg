from sqlalchemy import select

from app.config import ADMIN_IDS
from app.database.db import SessionLocal
from app.database.models import User


async def is_admin(telegram_id: int) -> bool:
    if telegram_id in ADMIN_IDS:
        return True
    async with SessionLocal() as session:
        result = await session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        user = result.scalar_one_or_none()
        if user and user.role == "admin":
            return True
    return False
