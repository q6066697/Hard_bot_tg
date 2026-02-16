from pathlib import Path

from openpyxl import Workbook
from sqlalchemy import select

from app.database.db import SessionLocal
from app.database.models import Receipt, User, Category


async def generate_excel(file_path: str) -> str:
    wb = Workbook()
    ws = wb.active
    ws.title = "Receipts"

    ws.append(["ID", "User", "Category", "File", "Date"])

    async with SessionLocal() as session:
        result = await session.execute(
            select(Receipt, User, Category)
            .join(User, Receipt.user_id == User.id)
            .join(Category, Receipt.category_id == Category.id)
        )
        rows = result.all()

        for receipt, user, category in rows:
            ws.append([
                receipt.id,
                user.username or str(user.telegram_id),
                category.name if category else "-",
                receipt.file_path,
                receipt.created_at.strftime("%Y-%m-%d %H:%M") if receipt.created_at else "",
            ])

    Path(file_path).parent.mkdir(parents=True, exist_ok=True)
    wb.save(file_path)
    return file_path
