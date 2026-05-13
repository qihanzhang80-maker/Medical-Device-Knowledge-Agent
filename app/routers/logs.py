from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.database import get_db
from app.schemas.conversation import ConversationOut
from app.crud import conversation as conv_crud

router = APIRouter(prefix="/api/logs", tags=["咨询记录"])


@router.get("/conversations", response_model=list[ConversationOut], summary="查看咨询记录")
async def list_conversations(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    needs_followup: Optional[bool] = Query(None, description="筛选待跟进记录"),
    db: AsyncSession = Depends(get_db),
) -> list[ConversationOut]:
    """
    查看历史咨询记录。
    - needs_followup=true：只看需要人工跟进的记录
    - needs_followup=false：只看系统自动回复的记录
    - 不传：返回全部记录（按时间倒序）
    """
    return await conv_crud.get_conversations(
        db, skip=skip, limit=limit, needs_followup=needs_followup
    )
