from pydantic import BaseModel, ConfigDict
from typing import Optional, Any
from datetime import datetime


class ConversationCreate(BaseModel):
    user_question: str
    intent: Optional[str] = None
    entities: Optional[dict[str, Any]] = None
    matched_knowledge: Optional[dict[str, Any]] = None
    reply: Optional[str] = None
    needs_followup: bool = False
    followup_reason: Optional[str] = None


class ConversationOut(ConversationCreate):
    model_config = ConfigDict(from_attributes=True)

    conv_id: int
    created_at: datetime
