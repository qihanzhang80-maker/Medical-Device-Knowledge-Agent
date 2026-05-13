from sqlalchemy import Column, Integer, String, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from app.database import Base


class ModelVariant(Base):
    __tablename__ = "models"

    model_id = Column(Integer, primary_key=True, autoincrement=True)
    product_id = Column(Integer, ForeignKey("products.product_id", ondelete="CASCADE"), nullable=False)
    model_name = Column(String(100), nullable=False, index=True, comment="型号名称，如 A100")
    specs = Column(JSON, comment="规格参数，如 {过滤精度: 15μm}")
    dimensions = Column(JSON, comment="尺寸，如 {length: 25, unit: cm}")
    material = Column(String(200), comment="材质")
    packaging = Column(String(200), comment="包装信息，如 100套/箱")
    price_range = Column(String(100), default="面议", comment="价格区间")
    stock_status = Column(
        Enum("in_stock", "low_stock", "out_of_stock"),
        default="in_stock",
        nullable=False,
        comment="库存状态"
    )

    product = relationship("Product", back_populates="variants")
