from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.qualification import Qualification
from app.schemas.qualification import QualificationCreate
from typing import Optional


async def create_qualification(db: AsyncSession, data: QualificationCreate) -> Qualification:
    qual = Qualification(**data.model_dump())
    db.add(qual)
    await db.flush()
    await db.refresh(qual)
    return qual


async def get_qualifications_by_product(db: AsyncSession, product_id: int) -> list[Qualification]:
    result = await db.execute(
        select(Qualification).where(Qualification.product_id == product_id)
    )
    return list(result.scalars().all())


async def get_qualification_by_reg_number(db: AsyncSession, reg_number: str) -> Optional[Qualification]:
    result = await db.execute(
        select(Qualification).where(Qualification.registration_number == reg_number)
    )
    return result.scalar_one_or_none()


async def get_all_qualifications(db: AsyncSession) -> list[Qualification]:
    result = await db.execute(select(Qualification))
    return list(result.scalars().all())
