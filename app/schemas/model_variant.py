from pydantic import BaseModel, ConfigDict
from typing import Literal, Optional, Any


class ModelVariantBase(BaseModel):
    model_config = ConfigDict(protected_namespaces=())

    product_id: int
    model_name: str
    specs: Optional[dict[str, Any]] = None
    dimensions: Optional[dict[str, Any]] = None
    material: Optional[str] = None
    packaging: Optional[str] = None
    price_range: str = "面议"
    stock_status: Literal["in_stock", "low_stock", "out_of_stock"] = "in_stock"


class ModelVariantCreate(ModelVariantBase):
    pass


class ModelVariantOut(ModelVariantBase):
    model_config = ConfigDict(from_attributes=True)

    model_id: int
