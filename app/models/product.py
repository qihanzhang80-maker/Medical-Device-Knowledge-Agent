from sqlalchemy import Column, Integer, String, Text, Enum, DateTime, func
from sqlalchemy.orm import relationship
from app.database import Base


class Product(Base):
    __tablename__ = "products"

    product_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(200), nullable=False, index=True, comment="产品名称")
    standard_name = Column(String(200), comment="标准名称（用于归一化）")
    category = Column(String(100), index=True, comment="产品类别")
    brand = Column(String(100), comment="品牌")
    department = Column(String(200), comment="适用科室，逗号分隔")
    description = Column(Text, comment="功能描述")
    scenarios = Column(Text, comment="适用场景")
    status = Column(
        Enum("active", "discontinued", "pending"),
        default="active",
        nullable=False,
        comment="状态"
    )
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    variants = relationship("ModelVariant", back_populates="product", cascade="all, delete-orphan")
    qualifications = relationship("Qualification", back_populates="product", cascade="all, delete-orphan")
