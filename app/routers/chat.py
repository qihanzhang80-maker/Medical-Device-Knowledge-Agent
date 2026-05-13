from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.chat import ChatQueryRequest, ChatResponse
from app.services.chat_service import get_chat_service, ChatService

router = APIRouter(prefix="/api/chat", tags=["问答"])


@router.post("/query", response_model=ChatResponse, summary="智能问答接口")
async def query(
    request: ChatQueryRequest,
    db: AsyncSession = Depends(get_db),
    chat_service: ChatService = Depends(get_chat_service),
) -> ChatResponse:
    """
    接收用户问题，经 NLP → KB → RAG 链路生成标准化回答。

    支持的问题类型：
    - 产品咨询：你们有一次性使用输液器吗？
    - 规格查询：A100 型号的规格是多少？
    - 价格咨询：这款产品多少钱？（触发人工跟进）
    - 资质查询：有没有注册证？
    - 科室适用：适合 ICU 使用的监护设备有哪些？
    - 库存查询：这个型号还有库存吗？
    - 经销商咨询：我是经销商，想了解批发价格。（触发人工跟进）
    """
    return await chat_service.process_query(
        question=request.question,
        db=db,
        user_id=request.user_id or "",
    )
