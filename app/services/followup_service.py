"""
人工跟进规则引擎。
评估每次对话是否需要人工介入，并记录原因。
"""
from __future__ import annotations
from dataclasses import dataclass
from app.nlp.ner_extractor import EntityResult
from app.nlp.intent_recognizer import IntentResult


@dataclass
class FollowupDecision:
    needs_followup: bool
    reason: str | None = None


# 规则定义：(条件函数, 原因文本, 优先级)
# 优先级越小越先命中
_RULES: list[tuple] = [
    (
        lambda intent, secondary, entities, has_hits: intent == "after_sales",
        "售后投诉需人工处理",
        1,
    ),
    (
        lambda intent, secondary, entities, has_hits: intent == "contact",
        "客户请求人工/联系方式",
        1,
    ),
    (
        lambda intent, secondary, entities, has_hits: intent == "product_price_inquiry",
        "价格查询需人工报价",
        2,
    ),
    (
        lambda intent, secondary, entities, has_hits: (
            intent == "purchase_order"
            and any(q > 100 for q in (entities.quantities or []))
        ),
        "大量采购意向需人工跟进",
        2,
    ),
    (
        lambda intent, secondary, entities, has_hits: intent == "qualification_bidding",
        "资质/招标文件需人工提供",
        3,
    ),
    (
        lambda intent, secondary, entities, has_hits: not has_hits,
        "知识库无匹配结果",
        4,
    ),
    (
        lambda intent, secondary, entities, has_hits: intent == "purchase_order",
        "采购意向需销售跟进",
        5,
    ),
]


class FollowupService:

    def evaluate(
        self,
        intent_result: IntentResult,
        entities: EntityResult,
        has_hits: bool,
    ) -> FollowupDecision:
        intent = intent_result.intent
        secondary = intent_result.secondary_intent

        for condition, reason, _ in sorted(_RULES, key=lambda x: x[2]):
            try:
                if condition(intent, secondary, entities, has_hits):
                    return FollowupDecision(needs_followup=True, reason=reason)
            except Exception:
                continue

        return FollowupDecision(needs_followup=False)


followup_service = FollowupService()
