"""Воркер: обрабатывает очередь экспорта, генерирует Excel, отправляет в админ-бот."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from aiogram import Bot
from aiogram.types import FSInputFile

from app.config import ADMIN_BOT_TOKEN, WORKER_POLL_INTERVAL
from app.database.db import engine, Base
from app.database.models import ExportJob
from app.services.export_queue import get_pending_export_job, mark_job_processing, mark_job_done, mark_job_failed
from app.services.export_excel import generate_excel


async def create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def process_export_jobs():
    bot = Bot(token=ADMIN_BOT_TOKEN)
    await create_tables()

    while True:
        try:
            job = await get_pending_export_job()
            if job:
                await mark_job_processing(job.id)
                file_path = f"media/export_{job.id}.xlsx"
                try:
                    await generate_excel(file_path)
                    await mark_job_done(job.id, file_path)

                    file = FSInputFile(file_path)
                    await bot.send_document(
                        chat_id=job.admin_telegram_id,
                        document=file,
                        caption="Выгрузка чеков готова.",
                    )
                except Exception as e:
                    await mark_job_failed(job.id)
                    await bot.send_message(
                        chat_id=job.admin_telegram_id,
                        text=f"Ошибка при формировании Excel: {e}",
                    )
                finally:
                    p = Path(file_path)
                    if p.exists():
                        p.unlink(missing_ok=True)

        except Exception as e:
            print(f"Worker error: {e}")

        await asyncio.sleep(WORKER_POLL_INTERVAL)


if __name__ == "__main__":
    asyncio.run(process_export_jobs())
