"""Очередь задач экспорта для воркера."""
from sqlalchemy import select

from app.database.db import SessionLocal
from app.database.models import ExportJob


async def create_export_job(admin_telegram_id: int) -> ExportJob:
    async with SessionLocal() as session:
        job = ExportJob(admin_telegram_id=admin_telegram_id, status="pending")
        session.add(job)
        await session.commit()
        await session.refresh(job)
        return job


async def get_pending_export_job() -> ExportJob | None:
    async with SessionLocal() as session:
        result = await session.execute(
            select(ExportJob).where(ExportJob.status == "pending").limit(1)
        )
        return result.scalar_one_or_none()


async def mark_job_processing(job_id: int):
    async with SessionLocal() as session:
        result = await session.execute(select(ExportJob).where(ExportJob.id == job_id))
        job = result.scalar_one_or_none()
        if job:
            job.status = "processing"
            await session.commit()


async def mark_job_done(job_id: int, file_path: str):
    async with SessionLocal() as session:
        result = await session.execute(select(ExportJob).where(ExportJob.id == job_id))
        job = result.scalar_one_or_none()
        if job:
            job.status = "done"
            job.file_path = file_path
            await session.commit()


async def mark_job_failed(job_id: int):
    async with SessionLocal() as session:
        result = await session.execute(select(ExportJob).where(ExportJob.id == job_id))
        job = result.scalar_one_or_none()
        if job:
            job.status = "failed"
            await session.commit()
