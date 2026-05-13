"""
FAISS 向量索引管理：构建、持久化、加载、检索。
支持 FAISS（默认）和 Chroma（可选）两种后端。
FAISS 使用 IndexFlatIP（精确内积，等价于归一化向量的余弦相似度）。
"""
from __future__ import annotations
import os
import json
import asyncio
import logging
import numpy as np
from dataclasses import dataclass, asdict
from typing import Any
from app.config import settings
from app.knowledge.embeddings import embedding_model

logger = logging.getLogger(__name__)


@dataclass
class VectorDocument:
    doc_id: str
    text: str
    source_type: str  # "product" | "faq" | "qualification" | "variant"
    metadata: dict[str, Any]


@dataclass
class SearchResult:
    doc_id: str
    source_type: str
    score: float
    metadata: dict[str, Any]
    text: str = ""


class FAISSVectorStore:

    def __init__(self, index_path: str) -> None:
        self.index_path = index_path
        self._index = None
        self._metadata: list[dict] = []

    @property
    def index_file(self) -> str:
        return os.path.join(self.index_path, "index.faiss")

    @property
    def meta_file(self) -> str:
        return os.path.join(self.index_path, "metadata.json")

    def build(self, documents: list[VectorDocument]) -> None:
        import faiss
        if not documents:
            logger.warning("文档列表为空，跳过索引构建")
            return

        texts = [d.text for d in documents]
        vectors = embedding_model.encode(texts, normalize=True)
        dim = vectors.shape[1]

        index = faiss.IndexFlatIP(dim)
        index.add(vectors)
        self._index = index
        self._metadata = [
            {"doc_id": d.doc_id, "source_type": d.source_type,
             "metadata": d.metadata, "text": d.text}
            for d in documents
        ]
        logger.info("FAISS 索引构建完成，共 %d 条文档", len(documents))
        self._persist()

    def _persist(self) -> None:
        import faiss
        os.makedirs(self.index_path, exist_ok=True)
        faiss.write_index(self._index, self.index_file)
        with open(self.meta_file, "w", encoding="utf-8") as f:
            json.dump(self._metadata, f, ensure_ascii=False, indent=2)
        logger.info("FAISS 索引已持久化到 %s", self.index_path)

    def load(self) -> bool:
        import faiss
        if not os.path.exists(self.index_file):
            logger.warning("FAISS 索引文件不存在，请先运行 build_index.py")
            return False
        self._index = faiss.read_index(self.index_file)
        with open(self.meta_file, "r", encoding="utf-8") as f:
            self._metadata = json.load(f)
        logger.info("FAISS 索引加载成功，共 %d 条文档", len(self._metadata))
        return True

    def search_sync(self, query_vec: np.ndarray, top_k: int = 5) -> list[SearchResult]:
        if self._index is None or self._index.ntotal == 0:
            return []
        query = query_vec.reshape(1, -1).astype(np.float32)
        k = min(top_k, self._index.ntotal)
        scores, indices = self._index.search(query, k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            meta = self._metadata[idx]
            results.append(SearchResult(
                doc_id=meta["doc_id"],
                source_type=meta["source_type"],
                score=float(score),
                metadata=meta["metadata"],
                text=meta.get("text", ""),
            ))
        return results

    async def search(self, query_vec: np.ndarray, top_k: int = 5) -> list[SearchResult]:
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.search_sync, query_vec, top_k)

    def is_ready(self) -> bool:
        return self._index is not None and self._index.ntotal > 0


class VectorStore:
    """统一入口，根据配置选择 FAISS 或 Chroma 后端。"""

    def __init__(self) -> None:
        self._backend: FAISSVectorStore | None = None
        self._init_backend()

    def _init_backend(self) -> None:
        if settings.vector_store_type == "faiss":
            self._backend = FAISSVectorStore(settings.vector_index_path)
        else:
            raise NotImplementedError("Chroma 后端暂未实现，请使用 faiss")

    def build(self, documents: list[VectorDocument]) -> None:
        self._backend.build(documents)

    def load(self) -> bool:
        return self._backend.load()

    async def search(self, query_vec: np.ndarray, top_k: int = 5) -> list[SearchResult]:
        return await self._backend.search(query_vec, top_k)

    def is_ready(self) -> bool:
        return self._backend.is_ready()


# 全局单例
_vector_store: VectorStore | None = None


def get_vector_store() -> VectorStore:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store


vector_store = get_vector_store()
