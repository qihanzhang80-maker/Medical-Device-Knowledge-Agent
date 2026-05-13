"""
自定义 LangChain BaseRetriever，融合向量检索和 SQL 结构化查询结果。
"""
from __future__ import annotations
from typing import Any
from langchain_core.retrievers import BaseRetriever
from langchain_core.documents import Document
from langchain_core.callbacks import CallbackManagerForRetrieverRun
from app.knowledge.vector_store import vector_store
from app.knowledge.embeddings import embedding_model
import logging

logger = logging.getLogger(__name__)


class MedicalDeviceRetriever(BaseRetriever):
    """
    双路检索器：
    - 路径 A：FAISS 向量相似度检索（语义查询）
    - 路径 B：SQL 结构化查询结果（已在 kb_service 中执行，通过 kb_context 传入）
    """
    top_k: int = 5
    kb_context: str = ""  # 由 ChatService 注入，SQL 查询结果文本

    class Config:
        arbitrary_types_allowed = True

    def _get_relevant_documents(
        self,
        query: str,
        *,
        run_manager: CallbackManagerForRetrieverRun,
    ) -> list[Document]:
        docs: list[Document] = []

        # SQL 结构化结果（已有文本，直接包装）
        if self.kb_context:
            docs.append(Document(
                page_content=self.kb_context,
                metadata={"source": "sql_structured", "score": 1.0},
            ))

        # 向量检索（语义相似度）
        if vector_store.is_ready():
            try:
                query_vec = embedding_model.encode_query(query)
                import asyncio
                results = asyncio.get_event_loop().run_until_complete(
                    vector_store.search(query_vec, top_k=self.top_k)
                ) if not asyncio.get_event_loop().is_running() else []
                # 同步调用 FAISS
                results = vector_store._backend.search_sync(query_vec, top_k=self.top_k)
                for r in results:
                    docs.append(Document(
                        page_content=r.text,
                        metadata={
                            "source": r.source_type,
                            "doc_id": r.doc_id,
                            "score": r.score,
                            **r.metadata,
                        },
                    ))
            except Exception as exc:
                logger.warning("向量检索失败：%s", exc)

        return docs
