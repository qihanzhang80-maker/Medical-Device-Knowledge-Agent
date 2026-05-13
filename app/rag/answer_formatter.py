"""
回答后处理与格式化。
将原始回答、意图、实体、KB 结果整合为最终标准化回复文本。
"""
from __future__ import annotations
from dataclasses import dataclass
from app.nlp.ner_extractor import EntityResult
from app.nlp.intent_recognizer import IntentResult
from app.rag.prompt_templates import PRICE_ANSWER_TEMPLATE, DISTRIBUTOR_TEMPLATE, NO_MATCH_TEMPLATE


@dataclass
class FormattedAnswer:
    text: str
    needs_followup: bool = False
    followup_reason: str | None = None


class AnswerFormatter:
    """
    根据意图和 KB 命中情况，对 LLM/模板回答进行后处理：
    - 价格类：追加跟进提示
    - 经销商类：替换为固定话术
    - 无命中：替换为标准无结果回复
    """

    def format(
        self,
        raw_answer: str,
        intent_result: IntentResult,
        entities: EntityResult,
        kb_results: dict,
        has_hits: bool,
    ) -> FormattedAnswer:
        intent = intent_result.intent
        secondary = intent_result.secondary_intent

        # 经销商咨询 → 固定话术
        if intent == "distributor_inquiry" or secondary == "distributor_inquiry":
            return FormattedAnswer(
                text=DISTRIBUTOR_TEMPLATE,
                needs_followup=True,
                followup_reason="经销商/批发咨询需人工跟进",
            )

        # 价格查询 → 拼接价格提示
        if intent == "price_query" or secondary == "price_query":
            product_info = (
                entities.standard_product_names[0]
                if entities.standard_product_names else "该产品"
            )
            price_text = PRICE_ANSWER_TEMPLATE.format(product_info=product_info)
            return FormattedAnswer(
                text=price_text,
                needs_followup=True,
                followup_reason="价格查询需人工报价",
            )

        # 售后投诉
        if intent == "after_sales":
            text = raw_answer or "感谢您的反馈，已将您的问题转交售后团队，将在1个工作日内联系您处理。"
            return FormattedAnswer(
                text=text,
                needs_followup=True,
                followup_reason="售后投诉需人工处理",
            )

        # 无命中
        if not has_hits and not raw_answer:
            return FormattedAnswer(
                text=NO_MATCH_TEMPLATE,
                needs_followup=True,
                followup_reason="知识库无匹配结果",
            )

        return FormattedAnswer(text=raw_answer or NO_MATCH_TEMPLATE)
