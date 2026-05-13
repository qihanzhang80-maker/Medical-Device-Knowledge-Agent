from sqlalchemy import Column, Integer, String, ForeignKey, Date, JSON
from sqlalchemy.orm import relationship
from app.database import Base


class Qualification(Base):
    __tablename__ = "qualifications"

    qual_id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.product_id", ondelete="CASCADE"), nullable=False)
    registration_number = Column(String(100), index=True, comment="注册证号")
    production_license = Column(String(100), comment="生产许可证号")
    company_qual = Column(String(200), comment="企业资质说明")
    expiry_date = Column(Date, comment="有效期")
    certification_info = Column(JSON, comment="认证信息，如 {CE: true, ISO13485: true}")

    product = relationship("Product", back_populates="qualifications")
