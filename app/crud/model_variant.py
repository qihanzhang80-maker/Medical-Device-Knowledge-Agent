from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.model_variant import ModelVariant
from app.schemas.model_variant import ModelVariantCreate
from typing import Optional


async def create_variant(db: AsyncSession, data: ModelVariantCreate) -> ModelVariant:
    variant = ModelVariant(**data.model_dump())
    db.add(variant)
    await db.flush()
    await db.refresh(variant)
    return variant


async def get_variants_by_product(db: AsyncSession, product_id: int) -> list[ModelVariant]:
    result = await db.execute(
        select(ModelVariant).where(ModelVariant.product_id == product_id)
    )
    return list(result.scalars().all())


async def get_variant_by_model_name(db: AsyncSession, model_name: str) -> Optional[ModelVariant]:
    result = await db.execute(
        select(ModelVariant).where(ModelVariant.model_name == model_name)
    )
    return result.scalar_one_or_none()


async def get_all_variants(db: AsyncSession) -> list[ModelVariant]:
    result = await db.execute(select(ModelVariant))
    return list(result.scalars().all())
