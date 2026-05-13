"""
混合意图识别器：语义相似度（sentence-transformers）+ 关键词规则双路融合。

决策逻辑：
  1. 关键词规则高置信度（≥0.85）→ 直接采信（精确匹配更可靠）
  2. 语义分类置信度充足（≥0.50）→ 以语义为主，关键词作为 secondary
  3. 均不确定 → 关键词结果兜底，最终 fallback general_inquiry
"""
from __future__ import annotations
import re
import logging
from dataclasses import dataclass, field
from app.nlp.patterns import INTENT_PATTERNS, INTENT_PRIORITY

logger = logging.getLogger(__name__)


@dataclass
class IntentResult:
    intent: str
    confidence: float
    secondary_intent: str | None = None
    matched_patterns: list[str] = field(default_factory=list)


class IntentRecognizer:
    """
    主意图识别入口，内部融合关键词规则和语义分类两路结果。
    """

    def __init__(self) -> None:
        self._compiled: dict[str, list[re.Pattern]] = {
            intent: [re.compile(p) for p in patterns]
            for intent, patterns in INTENT_PATTERNS.items()
            if patterns
        }

    # ──────────────────────────────────────────────
    # 公开接口
    # ──────────────────────────────────────────────

    def recognize(self, text: str) -> IntentResult:
        kw_result = self._keyword_recognize(text)
        sem_intent, sem_conf = self._semantic_recognize(text)

        # 关键词高置信度（精确命中），直接返回
        if kw_result and kw_result.confidence >= 0.82:
            secondary = sem_intent if sem_intent != kw_result.intent else None
            return IntentResult(
                intent=kw_result.intent,
                confidence=kw_result.confidence,
                secondary_intent=secondary,
                matched_patterns=kw_result.matched_patterns,
            )

        # 语义置信度足够，以语义为主
        if sem_conf >= 0.50:
            # 但若关键词命中了更高优先级的意图，关键词胜出
            if (kw_result and kw_result.intent != sem_intent
                    and kw_result.confidence >= 0.78
                    and INTENT_PRIORITY.get(kw_result.intent, 99) < INTENT_PRIORITY.get(sem_intent, 99)):
                return kw_result

            secondary = kw_result.intent if (kw_result and kw_result.intent != sem_intent) else None
            if kw_result and kw_result.intent == sem_intent:
                sem_conf = min(sem_conf + 0.08, 0.98)
            return IntentResult(
                intent=sem_intent,
                confidence=round(sem_conf, 3),
                secondary_intent=secondary,
            )

        # 关键词中等置信度
        if kw_result and kw_result.confidence >= 0.5:
            return kw_result

        # 兜底
        return IntentResult(intent="general_inquiry", confidence=0.3)

    # ──────────────────────────────────────────────
    # 内部：关键词规则路径
    # ──────────────────────────────────────────────

    def _keyword_recognize(self, text: str) -> IntentResult | None:
        scores: dict[str, float] = {}
        matched: dict[str, list[str]] = {}

        for intent, patterns in self._compiled.items():
            best = 0.0
            hits: list[str] = []
            for pat in patterns:
                m = pat.search(text)
                if m:
                    score = min(0.8 + len(m.group()) * 0.01, 0.98)
                    if score > best:
                        best = score
                    hits.append(m.group())
            if best > 0:
                scores[intent] = best
                matched[intent] = hits

        if not scores:
            return None

        sorted_intents = sorted(
            scores.items(),
            key=lambda x: (-x[1], INTENT_PRIORITY.get(x[0], 99)),
        )
        primary_intent, primary_score = sorted_intents[0]

        # 分差 < 0.10 时，高优先级意图胜出（避免泛匹配压制专项意图）
        for intent, score in sorted_intents[1:]:
            if primary_score - score < 0.10:
                if INTENT_PRIORITY.get(intent, 99) < INTENT_PRIORITY.get(primary_intent, 99):
                    primary_intent, primary_score = intent, score
            else:
                break

        secondary = None
        if len(sorted_intents) > 1:
            sec_intent, sec_score = sorted_intents[1]
            if sec_intent != primary_intent and primary_score - sec_score < 0.15:
                secondary = sec_intent

        return IntentResult(
            intent=primary_intent,
            confidence=round(primary_score, 3),
            secondary_intent=secondary,
            matched_patterns=matched.get(primary_intent, []),
        )

    # ──────────────────────────────────────────────
    # 内部：语义相似度路径
    # ──────────────────────────────────────────────

    def _semantic_recognize(self, text: str) -> tuple[str, float]:
        try:
            from app.nlp.semantic_intent import semantic_classifier
            return semantic_classifier.classify(text)
        except Exception as exc:
            logger.debug("语义分类异常（忽略）：%s", exc)
            return "general_inquiry", 0.0
