from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from app.models.product import Product
from app.schemas.product import ProductCreate, ProductUpdate
from typing import Optional


async def create_product(db: AsyncSession, data: ProductCreate) -> Product:
    product = Product(**data.model_dump())
    db.add(product)
    await db.flush()
    await db.refresh(product)
    return product


async def get_product(db: AsyncSession, product_id: int) -> Optional[Product]:
    result = await db.execute(select(Product).where(Product.product_id == product_id))
    return result.scalar_one_or_none()


async def get_products(
    db: AsyncSession,
    skip: int = 0,
    limit: int = 20,
    category: Optional[str] = None,
    status: str = "active",
) -> list[Product]:
    query = select(Product).where(Product.status == status)
    if category:
        query = query.where(Product.category == category)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def search_products_by_name(db: AsyncSession, name: str) -> list[Product]:
    """关键词搜索：优先全文检索，不满 2 字时 fallback 到 ILIKE。"""
    if len(name) >= 2:
        try:
            from sqlalchemy import text as sa_text
            ft_result = await db.execute(
                sa_text(
                    "SELECT * FROM products "
                    "WHERE MATCH(name, standard_name, description, scenarios) "
                    "AGAINST(:kw IN BOOLEAN MODE) AND status='active' "
                    "ORDER BY MATCH(name, standard_name, description, scenarios) "
                    "AGAINST(:kw IN BOOLEAN MODE) DESC LIMIT 10"
                ),
                {"kw": f"{name}*"},
            )
            rows = ft_result.fetchall()
            if rows:
                ids = [r[0] for r in rows]
                result = await db.execute(
                    select(Product).where(Product.product_id.in_(ids))
                )
                return list(result.scalars().all())
        except Exception:
            pass  # fallback to ILIKE

    result = await db.execute(
        select(Product).where(
            or_(
                Product.name.ilike(f"%{name}%"),
                Product.standard_name.ilike(f"%{name}%"),
            )
        ).where(Product.status == "active")
    )
    return list(result.scalars().all())


async def search_products_by_department(db: AsyncSession, department: str) -> list[Product]:
    result = await db.execute(
        select(Product)
        .where(Product.department.ilike(f"%{department}%"))
        .where(Product.status == "active")
    )
    return list(result.scalars().all())


async def search_products_by_category(db: AsyncSession, category: str) -> list[Product]:
    result = await db.execute(
        select(Product)
        .where(Product.category.ilike(f"%{category}%"))
        .where(Product.status == "active")
    )
    return list(result.scalars().all())


async def update_product(db: AsyncSession, product_id: int, data: ProductUpdate) -> Optional[Product]:
    product = await get_product(db, product_id)
    if not product:
        return None
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(product, field, value)
    await db.flush()
    await db.refresh(product)
    return product
