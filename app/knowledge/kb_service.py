"""
结构化 SQL 知识库查询服务。
与向量检索互补：精确型号/注册证号查询走此路径。
"""
from __future__ import annotations
import json
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from app.crud import product as product_crud
from app.crud import model_variant as variant_crud
from app.crud import qualification as qual_crud
from app.crud import faq as faq_crud
from app.nlp.ner_extractor import EntityResult
from app.nlp.intent_recognizer import IntentResult

logger = logging.getLogger(__name__)


class KBService:

    async def targeted_search(
        self,
        intent_result: IntentResult,
        entities: EntityResult,
        db: AsyncSession,
    ) -> dict:
        """
        根据意图和实体执行针对性 SQL 查询，返回结构化结果。
        """
        intent = intent_result.intent
        results: dict = {"products": [], "variants": [], "qualifications": [], "faqs": []}

        # 1. 按产品名搜索
        for name in entities.standard_product_names:
            products = await product_crud.search_products_by_name(db, name)
            results["products"].extend(products)

        # 2. 按科室搜索
        for dept in entities.departments:
            products = await product_crud.search_products_by_department(db, dept)
            for p in products:
                if p not in results["products"]:
                    results["products"].append(p)

        # 3. 按型号精确查询
        for model_name in entities.model_numbers:
            variant = await variant_crud.get_variant_by_model_name(db, model_name)
            if variant:
                results["variants"].append(variant)
                if not results["products"]:
                    product = await product_crud.get_product(db, variant.product_id)
                    if product:
                        results["products"].append(product)

        # 4. 资质查询
        if intent in ("qualification_check",) or entities.registration_numbers:
            if entities.registration_numbers:
                for reg in entities.registration_numbers:
                    qual = await qual_crud.get_qualification_by_reg_number(db, reg)
                    if qual:
                        results["qualifications"].append(qual)
            elif results["products"]:
                for p in results["products"]:
                    quals = await qual_crud.get_qualifications_by_product(db, p.product_id)
                    results["qualifications"].extend(quals)

        # 5. FAQ 搜索
        kw_list = (
            entities.standard_product_names
            + entities.model_numbers
            + entities.departments
        )
        if kw_list:
            faqs = await faq_crud.search_faqs_by_keywords(db, kw_list)
            results["faqs"].extend(faqs)

        # 为已找到产品的型号查询
        if results["products"] and not results["variants"]:
            for p in results["products"][:2]:
                variants = await variant_crud.get_variants_by_product(db, p.product_id)
                results["variants"].extend(variants)
                if not results["qualifications"]:
                    quals = await qual_crud.get_qualifications_by_product(db, p.product_id)
                    results["qualifications"].extend(quals)

        return results

    def build_context_text(self, kb_results: dict) -> str:
        """将 SQL 查询结果拼接为 RAG context 文本。"""
        parts = []

        for p in kb_results.get("products", []):
            parts.append(f"【产品】{p.name}（{p.standard_name or p.name}）")
            parts.append(f"  类别：{p.category}  品牌：{p.brand or '丹美医疗'}")
            parts.append(f"  适用科室：{p.department or '通用'}")
            if p.description:
                parts.append(f"  功能描述：{p.description}")
            if p.scenarios:
                parts.append(f"  适用场景：{p.scenarios}")

        for v in kb_results.get("variants", []):
            parts.append(f"【型号】{v.model_name}")
            if v.specs:
                specs_str = "  ".join([f"{k}: {val}" for k, val in v.specs.items()])
                parts.append(f"  规格参数：{specs_str}")
            if v.material:
                parts.append(f"  材质：{v.material}")
            if v.packaging:
                parts.append(f"  包装：{v.packaging}")
            stock_map = {"in_stock": "有现货", "low_stock": "库存紧张", "out_of_stock": "暂时缺货"}
            parts.append(f"  库存状态：{stock_map.get(v.stock_status, '未知')}")

        for q in kb_results.get("qualifications", []):
            parts.append(f"【资质】")
            if q.registration_number:
                parts.append(f"  注册证号：{q.registration_number}")
            if q.production_license:
                parts.append(f"  生产许可证：{q.production_license}")
            if q.expiry_date:
                parts.append(f"  有效期至：{q.expiry_date}")
            if q.certification_info:
                certs = [k for k, v in q.certification_info.items() if v]
                if certs:
                    parts.append(f"  认证：{', '.join(certs)}")

        for f in kb_results.get("faqs", []):
            parts.append(f"【FAQ】{f.standard_question or f.question}")
            parts.append(f"  {f.answer}")

        return "\n".join(parts) if parts else ""

    def build_matched_summary(self, kb_results: dict) -> dict:
        """构建命中知识摘要，存入 conversations 表。"""
        return {
            "product_ids": [p.product_id for p in kb_results.get("products", [])],
            "variant_ids": [v.model_id for v in kb_results.get("variants", [])],
            "qual_ids": [q.qual_id for q in kb_results.get("qualifications", [])],
            "faq_ids": [f.faq_id for f in kb_results.get("faqs", [])],
            "total_hits": sum(
                len(kb_results.get(k, []))
                for k in ("products", "variants", "qualifications", "faqs")
            ),
        }
