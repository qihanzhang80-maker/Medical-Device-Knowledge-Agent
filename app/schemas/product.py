from pydantic import BaseModel, ConfigDict
from typing import Literal, Optional
from datetime import datetime


class ProductBase(BaseModel):
    name: str
    standard_name: Optional[str] = None
    category: str
    brand: Optional[str] = None
    department: Optional[str] = None
    description: Optional[str] = None
    scenarios: Optional[str] = None
    status: Literal["active", "discontinued", "pending"] = "active"


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    standard_name: Optional[str] = None
    category: Optional[str] = None
    brand: Optional[str] = None
    department: Optional[str] = None
    description: Optional[str] = None
    scenarios: Optional[str] = None
    status: Optional[Literal["active", "discontinued", "pending"]] = None


class ProductOut(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    product_id: int
    created_at: datetime
    updated_at: datetime
