from sqlalchemy import Column, Integer, Text, String, Boolean, JSON, DateTime, func
from app.database import Base


class Conversation(Base):
    __tablename__ = "conversations"

    conv_id = Column(Integer, primary_key=True, autoincrement=True)
    user_question = Column(Text, nullable=False, comment="用户原始问题")
    intent = Column(String(50), comment="识别的意图")
    entities = Column(JSON, comment="抽取的实体")
    matched_knowledge = Column(JSON, comment="命中的知识库内容摘要")
    reply = Column(Text, comment="系统回复内容")
    needs_followup = Column(Boolean, default=False, nullable=False, comment="是否需要人工跟进")
    followup_reason = Column(String(200), comment="跟进原因")
    created_at = Column(DateTime, default=func.now(), nullable=False)
