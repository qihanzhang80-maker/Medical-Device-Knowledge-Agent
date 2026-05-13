from sqlalchemy import Column, Integer, Text, JSON, DateTime, func
from app.database import Base


class FAQ(Base):
    __tablename__ = "faqs"

    faq_id = Column(Integer, primary_key=True, autoincrement=True)
    question = Column(Text, nullable=False, comment="原始问题")
    standard_question = Column(Text, comment="标准问题（规范化）")
    answer = Column(Text, nullable=False, comment="标准回答")
    related_products = Column(JSON, comment="关联产品 ID 列表")
    tags = Column(JSON, comment="标签列表，用于检索")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
