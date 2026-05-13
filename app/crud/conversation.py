from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.models.conversation import Conversation
from app.schemas.conversation import ConversationCreate
from typing import Optional


async def create_conversation(db: AsyncSession, data: ConversationCreate) -> Conversation:
    conv = Conversation(**data.model_dump())
    db.add(conv)
    await db.flush()
    await db.refresh(conv)
    return conv


async def get_conversations(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 20,
    needs_followup: Optional[bool] = None,
) -> list[Conversation]:
    query = select(Conversation).order_by(desc(Conversation.created_at))
    if needs_followup is not None:
        query = query.where(Conversation.needs_followup == needs_followup)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_conversation(db: AsyncSession, conv_id: int) -> Optional[Conversation]:
    result = await db.execute(select(Conversation).where(Conversation.conv_id == conv_id))
    return result.scalar_one_or_none()
