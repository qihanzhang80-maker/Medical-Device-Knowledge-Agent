"""
ML 意图分类器：sentence-transformers 编码 + LogisticRegression。

训练脚本：scripts/train_intent_classifier.py
模型文件：models/intent_classifier/classifier.pkl

调用方式：
    result = ml_classifier.classify("怎么下单？")
    # → IntentResult(intent="purchase_order", confidence=0.91)
"""
from __future__ import annotations
import logging
import os
import pickle

logger = logging.getLogger(__name__)

_MODEL_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "models", "intent_classifier", "classifier.pkl",
)

# 置信度低于此阈值时降级为混合规则
CONFIDENCE_THRESHOLD = 0.38


class MLIntentClassifier:
    """懒加载：首次调用时才加载模型，避免启动时占用内存。"""

    def __init__(self) -> None:
        self._clf = None
        self._le = None
        self._st_model = None
        self._ready = False

    def _load(self) -> bool:
        if self._ready:
            return True
        if not os.path.exists(_MODEL_PATH):
            logger.warning("ML 分类器模型文件不存在：%s", _MODEL_PATH)
            return False
        try:
            with open(_MODEL_PATH, "rb") as f:
                data = pickle.load(f)
            self._clf = data["clf"]
            self._le = data["label_encoder"]
            from sentence_transformers import SentenceTransformer
            self._st_model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
            self._ready = True
            logger.info("ML 意图分类器加载成功")
            return True
        except Exception as e:
            logger.warning("ML 分类器加载失败：%s", e)
            return False

    def classify(self, text: str) -> tuple[str, float]:
        """
        返回 (intent, confidence)。
        模型未就绪或置信度不足时返回 ("", 0.0)，
        由调用方决定是否降级到混合规则。
        """
        if not self._load():
            return "", 0.0
        try:
            vec = self._st_model.encode([text], normalize_embeddings=True)
            proba = self._clf.predict_proba(vec)[0]
            idx = int(proba.argmax())
            confidence = float(proba[idx])
            intent = self._le.inverse_transform([idx])[0]
            return intent, round(confidence, 3)
        except Exception as e:
            logger.debug("ML 分类异常：%s", e)
            return "", 0.0

    @property
    def is_ready(self) -> bool:
        return self._load()


# 全局单例
ml_classifier = MLIntentClassifier()
