import logging
from fastapi import APIRouter, Request, Depends, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.wecom.callback_handler import callback_handler
from app.wecom.message_sender import message_sender
from app.services.chat_service import get_chat_service, ChatService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/wecom", tags=["企业微信"])


@router.get("/callback", summary="企业微信 URL 接入验证")
async def verify_callback(
    msg_signature: str = Query(""),
    timestamp: str = Query(""),
    nonce: str = Query(""),
    echostr: str = Query(""),
) -> Response:
    """企业微信配置回调 URL 时的验证请求（GET）。"""
    result = callback_handler.handle_url_verification(msg_signature, timestamp, nonce, echostr)
    if result is None:
        return Response(content="signature error", status_code=403)
    return Response(content=result, media_type="text/plain")


@router.post("/callback", summary="企业微信消息回调")
async def message_callback(
    request: Request,
    db: AsyncSession = Depends(get_db),
    chat_service: ChatService = Depends(get_chat_service),
    msg_signature: str = Query(""),
    timestamp: str = Query(""),
    nonce: str = Query(""),
) -> Response:
    """
    接收企业微信消息回调（POST）。
    解析用户消息 → 调用问答服务 → 通过企业微信 API 回复用户。
    """
    body = await request.body()
    msg = callback_handler.parse_message(body, msg_signature, timestamp, nonce)

    if not msg:
        return Response(content="success", media_type="text/plain")

    if msg["msg_type"] == "text":
        question = msg.get("content", "").strip()
        from_user = msg.get("from_user", "")
        if not question:
            return Response(content="success", media_type="text/plain")

        try:
            chat_response = await chat_service.process_query(
                question=question,
                db=db,
                user_id=from_user,
            )
            await message_sender.send_text(from_user, chat_response.answer)
        except Exception as e:
            logger.error("处理企业微信消息失败：%s", e, exc_info=True)
            await message_sender.send_text(from_user, "抱歉，系统处理中遇到问题，请稍后重试或联系客服。")

    return Response(content="success", media_type="text/plain")
