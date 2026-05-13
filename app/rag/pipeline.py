"""
RAG 主编排器。
LLM 可选：LLM_PROVIDER=none 时使用 _template_answer() 生成确定性回答，
配置了 openai/anthropic 时调用 LangChain Chain 生成回答。
"""
from __future__ import annotations
import json
import logging
from dataclasses import dataclass
from app.config import settings
from app.nlp.ner_extractor import EntityResult
from app.nlp.intent_recognizer import IntentResult
from app.rag.retriever import MedicalDeviceRetriever
from app.rag.answer_formatter import AnswerFormatter, FormattedAnswer

logger = logging.getLogger(__name__)


@dataclass
class RAGResult:
    answer: str
    needs_followup: bool
    followup_reason: str | None
    intent: str
    source_docs_count: int = 0


class RAGPipeline:

    def __init__(self) -> None:
        self.formatter = AnswerFormatter()
        self._llm = None
        self._llm_loaded = False

    def _has_llm(self) -> bool:
        return (
            (settings.llm_provider == "qwen" and bool(settings.qwen_api_key)) or
            (settings.llm_provider == "openai" and bool(settings.openai_api_key)) or
            (settings.llm_provider == "anthropic" and bool(settings.anthropic_api_key))
        )

    async def run(
        self,
        question: str,
        intent_result: IntentResult,
        entities: EntityResult,
        kb_results: dict,
        kb_context: str,
    ) -> RAGResult:
        has_hits = any(kb_results.get(k) for k in ("products", "variants", "qualifications", "faqs"))

        # 价格/经销商/售后 → 固定话术，不调 LLM
        if intent_result.intent in ("price_query", "distributor_inquiry", "after_sales"):
            formatted = self.formatter.format("", intent_result, entities, kb_results, has_hits)
            return RAGResult(
                answer=formatted.text,
                needs_followup=formatted.needs_followup,
                followup_reason=formatted.followup_reason,
                intent=intent_result.intent,
                source_docs_count=0,
            )

        # 尝试 LLM（有无 KB 命中均可调用，用于处理问候/闲聊/知识库问答）
        raw_answer = ""
        if self._has_llm():
            try:
                raw_answer = await self._llm_answer(question, intent_result, entities, kb_context)
            except Exception as e:
                import traceback
                logger.warning("LLM 调用失败：%s\n%s", e, traceback.format_exc())

        # LLM 不可用或失败 → 模板回答
        if not raw_answer:
            raw_answer = self._template_answer(intent_result, entities, kb_results)

        formatted = self.formatter.format(raw_answer, intent_result, entities, kb_results, has_hits)
        return RAGResult(
            answer=formatted.text,
            needs_followup=formatted.needs_followup,
            followup_reason=formatted.followup_reason,
            intent=intent_result.intent,
            source_docs_count=has_hits,
        )

    async def _llm_answer(self, question: str, intent_result: IntentResult,
                          entities: EntityResult, context: str) -> str:
        import httpx
        system_prompt = (
            "你是丹美医疗的专业客服助手，负责解答医疗器械产品的各类咨询。"
            "回答要简洁专业，使用中文。"
            "如知识库有相关信息，基于这些信息回答；"
            "如果是问候或闲聊，正常礼貌回应即可，不要强行联系医疗产品。"
        )
        user_content = question
        if context:
            user_content = f"知识库参考信息：\n{context}\n\n客户问题：{question}"

        if settings.llm_provider == "qwen":
            url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
            api_key = settings.qwen_api_key
            model = settings.qwen_model
        elif settings.llm_provider == "openai":
            url = "https://api.openai.com/v1/chat/completions"
            api_key = settings.openai_api_key
            model = settings.openai_model
        else:
            return ""

        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            "temperature": 0.7,
            "max_tokens": 800,
        }
        async with httpx.AsyncClient(timeout=30.0, trust_env=False) as client:
            resp = await client.post(
                url,
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json=payload,
            )
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"]

    def _template_answer(
        self,
        intent_result: IntentResult,
        entities: EntityResult,
        kb_results: dict,
    ) -> str:
        intent = intent_result.intent
        products = kb_results.get("products", [])
        variants = kb_results.get("variants", [])
        qualifications = kb_results.get("qualifications", [])
        faqs = kb_results.get("faqs", [])

        parts = []

        # 规格参数查询
        if intent == "spec_query" and variants:
            for v in variants[:3]:
                parts.append(f"型号：{v.model_name}")
                if v.specs:
                    for k, val in v.specs.items():
                        parts.append(f"  {k}：{val}")
                if v.material:
                    parts.append(f"  材质：{v.material}")
                if v.packaging:
                    parts.append(f"  包装：{v.packaging}")
                stock_map = {"in_stock": "有现货", "low_stock": "库存紧张", "out_of_stock": "暂时缺货"}
                parts.append(f"  库存：{stock_map.get(v.stock_status, '未知')}")
            return "\n".join(parts)

        # 资质查询
        if intent == "qualification_check" and qualifications:
            for q in qualifications[:2]:
                if q.registration_number:
                    parts.append(f"注册证号：{q.registration_number}")
                if q.production_license:
                    parts.append(f"生产许可证：{q.production_license}")
                if q.expiry_date:
                    parts.append(f"有效期至：{q.expiry_date}")
                if q.certification_info:
                    certs = [k for k, v in q.certification_info.items() if v]
                    if certs:
                        parts.append(f"认证：{', '.join(certs)}")
            return "\n".join(parts) if parts else ""

        # 库存查询
        if intent == "stock_query" and variants:
            stock_map = {"in_stock": "有现货", "low_stock": "库存紧张", "out_of_stock": "暂时缺货"}
            for v in variants[:3]:
                parts.append(f"{v.model_name}：{stock_map.get(v.stock_status, '未知')}")
            return "；".join(parts)

        # 产品/科室查询
        if products:
            product = products[0]
            parts.append(f"我们有{product.name}（{product.standard_name or product.name}）")
            if product.description:
                parts.append(f"产品特点：{product.description}")
            if product.department:
                parts.append(f"适用科室：{product.department}")
            if variants:
                model_names = [v.model_name for v in variants[:5]]
                parts.append(f"可选型号：{', '.join(model_names)}")
            return "，".join(parts[:2]) + "\n" + "\n".join(parts[2:]) if parts else ""

        # FAQ 直接返回答案
        if faqs:
            return faqs[0].answer

        return ""
