"""
HuggingFace BERT 接口 Stub。

当前行为：
- 如果未配置 BERT_MODEL_PATH，所有方法返回 None，触发关键词规则 fallback。
- 如果配置了模型路径，加载 HuggingFace 模型并执行真实推理。

接入真实模型的步骤：
1. 在 .env 中设置 BERT_MODEL_PATH=<本地路径或 HuggingFace model id>
2. 按需实现 _load_model() 和 _classify() 方法
3. 模型需输出 intent 标签，与 INTENT_PATTERNS 的 key 保持一致
"""
from __future__ import annotations
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class BERTClassifier:

    def __init__(self, model_path: str = "") -> None:
        self.model_path = model_path
        self.available = False
        self._model = None
        self._tokenizer = None

        if model_path and os.path.exists(model_path):
            try:
                self._load_model(model_path)
                self.available = True
                logger.info("BERT 模型加载成功：%s", model_path)
            except Exception as exc:
                logger.warning("BERT 模型加载失败，将使用关键词 fallback：%s", exc)

    def _load_model(self, path: str) -> None:
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self._tokenizer = AutoTokenizer.from_pretrained(path)
        self._model = AutoModelForSequenceClassification.from_pretrained(path)
        self._model.eval()

    def classify_intent(self, text: str) -> Optional[dict]:
        """
        返回 {"intent": str, "confidence": float} 或 None（触发 fallback）。
        """
        if not self.available or self._model is None:
            return None
        try:
            return self._classify(text)
        except Exception as exc:
            logger.warning("BERT 推理失败，使用 fallback：%s", exc)
            return None

    def _classify(self, text: str) -> dict:
        import torch
        inputs = self._tokenizer(
            text, return_tensors="pt", max_length=128, truncation=True, padding=True
        )
        with torch.no_grad():
            logits = self._model(**inputs).logits
        probs = torch.softmax(logits, dim=-1)
        pred_idx = probs.argmax().item()
        confidence = probs[0][pred_idx].item()
        # id2label 由模型 config 提供
        label = self._model.config.id2label.get(pred_idx, "general_inquiry")
        return {"intent": label, "confidence": round(confidence, 3)}

    def similarity_score(self, text_a: str, text_b: str) -> float:
        """
        基于 sentence-transformers 计算两段文本的余弦相似度。
        用于 FAQ 语义匹配（无需 BERT 分类模型）。
        """
        try:
            from sentence_transformers import SentenceTransformer, util
            from app.knowledge.embeddings import embedding_model
            vec_a = embedding_model.encode_query(text_a)
            vec_b = embedding_model.encode_query(text_b)
            import numpy as np
            cos = float(
                np.dot(vec_a, vec_b) / (np.linalg.norm(vec_a) * np.linalg.norm(vec_b) + 1e-8)
            )
            return max(0.0, cos)
        except Exception:
            return 0.0
