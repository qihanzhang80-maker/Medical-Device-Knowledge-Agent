from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from app.models.faq import FAQ
from app.schemas.faq import FAQCreate
from typing import Optional


async def create_faq(db: AsyncSession, data: FAQCreate) -> FAQ:
    faq = FAQ(**data.model_dump())
    db.add(faq)
    await db.flush()
    await db.refresh(faq)
    return faq


async def get_faq(db: AsyncSession, faq_id: int) -> Optional[FAQ]:
    result = await db.execute(select(FAQ).where(FAQ.faq_id == faq_id))
    return result.scalar_one_or_none()


async def get_all_faqs(db: AsyncSession) -> list[FAQ]:
    result = await db.execute(select(FAQ))
    return list(result.scalars().all())


async def search_faqs_by_keywords(db: AsyncSession, keywords: list[str]) -> list[FAQ]:
    if not keywords:
        return []
    conditions = []
    for kw in keywords:
        conditions.append(FAQ.question.ilike(f"%{kw}%"))
        conditions.append(FAQ.standard_question.ilike(f"%{kw}%"))
        conditions.append(FAQ.answer.ilike(f"%{kw}%"))
    result = await db.execute(select(FAQ).where(or_(*conditions)).limit(5))
    return list(result.scalars().all())
