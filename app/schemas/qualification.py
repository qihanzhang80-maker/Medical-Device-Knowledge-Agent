from pydantic import BaseModel, ConfigDict
from typing import Optional, Any
from datetime import date


class QualificationBase(BaseModel):
    product_id: int
    registration_number: Optional[str] = None
    production_license: Optional[str] = None
    company_qual: Optional[str] = None
    expiry_date: Optional[date] = None
    certification_info: Optional[dict[str, Any]] = None


class QualificationCreate(QualificationBase):
    pass


class QualificationOut(QualificationBase):
    model_config = ConfigDict(from_attributes=True)

    qual_id: int
