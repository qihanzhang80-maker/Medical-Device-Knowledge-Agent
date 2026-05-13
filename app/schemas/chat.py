from pydantic import BaseModel, Field
from typing import Optional, Any


class ChatQueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000, description="用户问题")
    user_id: Optional[str] = Field(None, description="企业微信用户 ID")
    source: str = Field("api", description="来源渠道，api / wecom")


class ChatResponse(BaseModel):
    answer: str = Field(..., description="系统回答")
    needs_followup: bool = Field(False, description="是否需要人工跟进")
    followup_reason: Optional[str] = Field(None, description="跟进原因")
    intent: str = Field("general_inquiry", description="识别的意图")
    confidence: Optional[float] = Field(None, description="意图置信度")
    matched_sources: Optional[list[dict[str, Any]]] = Field(None, description="命中的知识来源")


class WeComTextMessage(BaseModel):
    from_user: str
    to_user: str
    msg_type: str
    content: str
    msg_id: Optional[str] = None
