"""
顶层对话编排器（最核心模块）。
整合 NLP → KB → RAG → 跟进规则 → 记录日志的完整链路。
"""
from __future__ import annotations
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from app.nlp.intent_recognizer import IntentRecognizer
from app.nlp.ner_extractor import NERExtractor
from app.nlp.bert_stub import BERTClassifier
from app.nlp.ml_intent_classifier import ml_classifier, CONFIDENCE_THRESHOLD
from app.knowledge.kb_service import KBService
from app.knowledge.vector_store import vector_store
from app.knowledge.embeddings import embedding_model
from app.rag.pipeline import RAGPipeline
from app.services.followup_service import FollowupService
from app.crud import conversation as conv_crud
from app.schemas.chat import ChatResponse
from app.schemas.conversation import ConversationCreate
from app.config import settings

logger = logging.getLogger(__name__)


class ChatService:

    def __init__(self) -> None:
        self.intent_recognizer = IntentRecognizer()
        self.ner_extractor = NERExtractor()
        self.bert_classifier = BERTClassifier(settings.bert_model_path)
        self.kb_service = KBService()
        self.rag_pipeline = RAGPipeline()
        self.followup_service = FollowupService()

    async def process_query(self, question: str, db: AsyncSession, user_id: str = "") -> ChatResponse:
        """
        完整问答链路：NER → 意图识别 → SQL 查询 → RAG → 跟进规则 → 记录 → 返回。
        """
        logger.info("处理问题：%s（用户：%s）", question, user_id or "匿名")

        # 1. 实体抽取（规则 NER + LLM 增强）
        entities = await self.ner_extractor.extract_with_llm(question)

        # 2. 意图识别：ML 分类器优先，置信度不足时降级到混合规则
        # 旧意图名→新意图名映射（降级路径兜底）
        _INTENT_REMAP = {
            "price_query": "product_price_inquiry",
            "purchase_intent": "purchase_order",
            "distributor_inquiry": "purchase_order",
            "stock_query": "logistics_query",
            "qualification_check": "qualification_bidding",
            "department_fit": "product_price_inquiry",
            "product_inquiry": "product_price_inquiry",
            "general_inquiry": "product_price_inquiry",
        }
        ml_intent, ml_conf = ml_classifier.classify(question)
        if ml_intent and ml_conf >= CONFIDENCE_THRESHOLD:
            from app.nlp.intent_recognizer import IntentResult
            intent_result = IntentResult(intent=ml_intent, confidence=ml_conf)
        else:
            fallback = self.intent_recognizer.recognize(question)
            fallback.intent = _INTENT_REMAP.get(fallback.intent, fallback.intent)
            intent_result = fallback

        logger.debug("意图：%s（%.2f），实体：%s", intent_result.intent, intent_result.confidence, entities.to_dict())

        # 3. 结构化 SQL 查询
        kb_results = await self.kb_service.targeted_search(intent_result, entities, db)
        kb_context = self.kb_service.build_context_text(kb_results)

        # 3b. FAISS 向量检索补充（SQL 无结果时尤为关键）
        vector_hits = False
        if vector_store.is_ready():
            try:
                query_vec = embedding_model.encode_query(question)
                vec_results = await vector_store.search(query_vec, top_k=5)
                relevant = [r for r in vec_results if r.score > 0.25]
                if relevant:
                    vector_hits = True
                    vec_text = "\n".join([r.text for r in relevant])
                    kb_context = (kb_context + "\n" + vec_text).strip() if kb_context else vec_text
            except Exception as exc:
                logger.warning("向量检索失败：%s", exc)

        # 4. RAG 流水线（含 LLM 或模板回答）
        rag_result = await self.rag_pipeline.run(
            question=question,
            intent_result=intent_result,
            entities=entities,
            kb_results=kb_results,
            kb_context=kb_context,
        )

        # 5. 人工跟进规则评估
        has_hits = (
            any(kb_results.get(k) for k in ("products", "variants", "qualifications", "faqs"))
            or vector_hits
        )
        followup = self.followup_service.evaluate(intent_result, entities, has_hits)

        # 合并 RAG 和 followup 的跟进标志（任一为 True 即需跟进）
        final_followup = rag_result.needs_followup or followup.needs_followup
        final_reason = rag_result.followup_reason or followup.reason

        # 6. 记录咨询日志
        matched_summary = self.kb_service.build_matched_summary(kb_results)
        try:
            await conv_crud.create_conversation(db, ConversationCreate(
                user_question=question,
                intent=intent_result.intent,
                entities=entities.to_dict(),
                matched_knowledge=matched_summary,
                reply=rag_result.answer,
                needs_followup=final_followup,
                followup_reason=final_reason,
            ))
        except Exception as e:
            logger.warning("咨询记录保存失败：%s", e)

        return ChatResponse(
            answer=rag_result.answer,
            needs_followup=final_followup,
            followup_reason=final_reason,
            intent=intent_result.intent,
            confidence=intent_result.confidence,
            matched_sources=[matched_summary] if has_hits else None,
        )


# 全局单例（FastAPI 依赖注入）
_chat_service: ChatService | None = None


def get_chat_service() -> ChatService:
    global _chat_service
    if _chat_service is None:
        _chat_service = ChatService()
    return _chat_service
