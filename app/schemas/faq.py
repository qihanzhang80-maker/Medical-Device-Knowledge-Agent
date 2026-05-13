from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime


class FAQBase(BaseModel):
    question: str
    standard_question: Optional[str] = None
    answer: str
    related_products: Optional[list[int]] = None
    tags: Optional[list[str]] = None


class FAQCreate(FAQBase):
    pass


class FAQOut(FAQBase):
    model_config = ConfigDict(from_attributes=True)

    faq_id: int
    updated_at: datetime
