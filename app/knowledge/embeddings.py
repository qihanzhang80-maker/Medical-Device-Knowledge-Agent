"""
sentence-transformers 嵌入模型封装。
使用 paraphrase-multilingual-MiniLM-L12-v2，原生支持中文，384 维。
懒加载 + 类级别单例，避免重复下载和内存浪费。
"""
import numpy as np
import logging
from app.config import settings

logger = logging.getLogger(__name__)

_instance: "EmbeddingModel | None" = None


class EmbeddingModel:

    def __init__(self) -> None:
        self._model = None

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        from sentence_transformers import SentenceTransformer
        logger.info("加载嵌入模型：%s", settings.embedding_model)
        self._model = SentenceTransformer(
            settings.embedding_model,
            cache_folder=settings.embedding_cache_dir,
        )
        logger.info("嵌入模型加载完成")

    def encode(self, texts: list[str], normalize: bool = True) -> np.ndarray:
        self._ensure_loaded()
        vectors = self._model.encode(texts, convert_to_numpy=True, show_progress_bar=False)
        if normalize:
            norms = np.linalg.norm(vectors, axis=1, keepdims=True)
            vectors = vectors / (norms + 1e-8)
        return vectors.astype(np.float32)

    def encode_query(self, text: str, normalize: bool = True) -> np.ndarray:
        return self.encode([text], normalize=normalize)[0]

    @property
    def dim(self) -> int:
        self._ensure_loaded()
        return self._model.get_sentence_embedding_dimension()


def get_embedding_model() -> EmbeddingModel:
    global _instance
    if _instance is None:
        _instance = EmbeddingModel()
    return _instance


# 模块级单例，供其他模块直接导入
embedding_model = get_embedding_model()
