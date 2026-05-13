import asyncio
import logging
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import get_db
from app.schemas.product import ProductCreate, ProductOut
from app.schemas.model_variant import ModelVariantCreate, ModelVariantOut
from app.schemas.qualification import QualificationCreate, QualificationOut
from app.schemas.faq import FAQCreate, FAQOut
from app.crud import product as product_crud
from app.crud import model_variant as variant_crud
from app.crud import qualification as qual_crud
from app.crud import faq as faq_crud
from app.services.index_service import index_service
from typing import Optional

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/kb", tags=["知识库管理"])


# ── 产品接口 ──────────────────────────────────────────────

@router.post("/products", response_model=ProductOut, summary="新增产品")
async def add_product(
    data: ProductCreate,
    db: AsyncSession = Depends(get_db),
) -> ProductOut:
    return await product_crud.create_product(db, data)


@router.get("/products", response_model=list[ProductOut], summary="查询产品列表")
async def list_products(
    skip: int = 0,
    limit: int = 20,
    category: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
) -> list[ProductOut]:
    return await product_crud.get_products(db, skip=skip, limit=limit, category=category)


@router.get("/products/{product_id}", response_model=ProductOut, summary="查询单个产品")
async def get_product(product_id: int, db: AsyncSession = Depends(get_db)) -> ProductOut:
    product = await product_crud.get_product(db, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="产品不存在")
    return product


# ── 型号接口 ──────────────────────────────────────────────

@router.post("/models", response_model=ModelVariantOut, summary="新增型号")
async def add_model(
    data: ModelVariantCreate,
    db: AsyncSession = Depends(get_db),
) -> ModelVariantOut:
    product = await product_crud.get_product(db, data.product_id)
    if not product:
        raise HTTPException(status_code=404, detail="关联产品不存在")
    return await variant_crud.create_variant(db, data)


@router.get("/models/{product_id}", response_model=list[ModelVariantOut], summary="查询产品型号列表")
async def list_models(product_id: int, db: AsyncSession = Depends(get_db)) -> list[ModelVariantOut]:
    return await variant_crud.get_variants_by_product(db, product_id)


# ── 资质接口 ──────────────────────────────────────────────

@router.post("/qualifications", response_model=QualificationOut, summary="新增资质")
async def add_qualification(
    data: QualificationCreate,
    db: AsyncSession = Depends(get_db),
) -> QualificationOut:
    return await qual_crud.create_qualification(db, data)


# ── FAQ 接口 ─────────────────────────────────────────────

@router.post("/faqs", response_model=FAQOut, summary="新增 FAQ")
async def add_faq(
    data: FAQCreate,
    db: AsyncSession = Depends(get_db),
) -> FAQOut:
    return await faq_crud.create_faq(db, data)


@router.get("/faqs", response_model=list[FAQOut], summary="查询 FAQ 列表")
async def list_faqs(db: AsyncSession = Depends(get_db)) -> list[FAQOut]:
    return await faq_crud.get_all_faqs(db)


# ── 索引重建 ─────────────────────────────────────────────

_rebuild_task: asyncio.Task | None = None


@router.post("/rebuild-index", summary="重建向量索引（异步后台任务）")
async def rebuild_index(
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    触发向量索引全量重建，在后台执行，立即返回任务已提交。
    重建完成后新查询自动使用新索引。
    """
    async def _rebuild() -> None:
        try:
            count = await index_service.rebuild(db)
            logger.info("向量索引重建成功，共 %d 条文档", count)
        except Exception as e:
            logger.error("向量索引重建失败：%s", e, exc_info=True)

    background_tasks.add_task(_rebuild)
    return {"message": "向量索引重建任务已提交，正在后台执行"}
