"""
向量索引重建服务。
从 MySQL 拉取所有产品、型号、资质、FAQ，构建 FAISS 索引并持久化。
"""
from __future__ import annotations
import json
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from app.crud import product as product_crud
from app.crud import model_variant as variant_crud
from app.crud import qualification as qual_crud
from app.crud import faq as faq_crud
from app.knowledge.vector_store import VectorDocument, vector_store

logger = logging.getLogger(__name__)


class IndexService:

    async def rebuild(self, db: AsyncSession) -> int:
        """重建向量索引，返回索引文档数量。"""
        documents: list[VectorDocument] = []

        products = await product_crud.get_products(db, skip=0, limit=10000, status="active")
        for p in products:
            variants = await variant_crud.get_variants_by_product(db, p.product_id)
            variant_text = " ".join([
                f"{v.model_name} {json.dumps(v.specs or {}, ensure_ascii=False)}"
                for v in variants
            ])
            text = (
                f"{p.name} {p.standard_name or ''} {p.category or ''} "
                f"{p.brand or ''} {p.department or ''} "
                f"{p.description or ''} {p.scenarios or ''} {variant_text}"
            ).strip()
            documents.append(VectorDocument(
                doc_id=f"product_{p.product_id}",
                text=text,
                source_type="product",
                metadata={
                    "product_id": p.product_id,
                    "name": p.name,
                    "category": p.category,
                    "department": p.department,
                },
            ))

            # 各型号单独索引
            for v in variants:
                spec_text = json.dumps(v.specs or {}, ensure_ascii=False)
                v_text = (
                    f"{p.name} {v.model_name} {spec_text} "
                    f"{v.material or ''} {v.packaging or ''}"
                )
                documents.append(VectorDocument(
                    doc_id=f"variant_{v.model_id}",
                    text=v_text,
                    source_type="variant",
                    metadata={
                        "model_id": v.model_id,
                        "model_name": v.model_name,
                        "product_id": p.product_id,
                        "specs": v.specs,
                        "stock_status": v.stock_status,
                    },
                ))

        # 资质索引
        quals = await qual_crud.get_all_qualifications(db)
        for q in quals:
            product = await product_crud.get_product(db, q.product_id)
            product_name = product.name if product else "未知产品"
            text = (
                f"{product_name} 注册证 {q.registration_number or ''} "
                f"{q.production_license or ''} 资质 认证"
            )
            documents.append(VectorDocument(
                doc_id=f"qual_{q.qual_id}",
                text=text,
                source_type="qualification",
                metadata={
                    "qual_id": q.qual_id,
                    "product_id": q.product_id,
                    "registration_number": q.registration_number,
                    "expiry_date": str(q.expiry_date) if q.expiry_date else "",
                    "certification_info": q.certification_info,
                },
            ))

        # FAQ 索引
        faqs = await faq_crud.get_all_faqs(db)
        for f in faqs:
            text = f"{f.question} {f.standard_question or ''} {f.answer}"
            documents.append(VectorDocument(
                doc_id=f"faq_{f.faq_id}",
                text=text,
                source_type="faq",
                metadata={
                    "faq_id": f.faq_id,
                    "question": f.question,
                    "answer": f.answer,
                    "tags": f.tags,
                },
            ))

        if not documents:
            logger.warning("知识库为空，无法构建索引，请先导入数据")
            return 0

        vector_store.build(documents)
        logger.info("向量索引重建完成，共 %d 条文档", len(documents))
        return len(documents)


index_service = IndexService()
