"""
基于 sentence-transformers 余弦相似度的语义意图分类器。
每种意图维护一组示例句，查询时通过 top-k 相似度均值投票确定意图。
无需标注数据训练，属于零样本语义分类（zero-shot semantic classification）。
"""
from __future__ import annotations
import numpy as np
import logging
from app.nlp.patterns import INTENT_PRIORITY

logger = logging.getLogger(__name__)

# 每种意图的示例句库（覆盖医疗器械咨询场景）
INTENT_EXAMPLES: dict[str, list[str]] = {
    "price_query": [
        "这个产品多少钱", "价格怎么算", "有报价单吗",
        "批发价是多少", "能打折吗", "多少钱一盒",
        "零售价格是多少", "询一下价格", "费用大概是多少",
    ],
    "qualification_check": [
        "有注册证吗", "产品有CE认证吗", "注册证号是多少",
        "资质齐全吗", "有生产许可证吗", "通过了哪些认证",
        "符合医疗器械标准吗", "有没有NMPA认证", "证件齐全吗",
    ],
    "stock_query": [
        "现在有货吗", "库存还有多少", "什么时候能到货",
        "这个型号缺货吗", "有没有现货", "能马上发货吗",
        "货期多久", "断货了吗",
    ],
    "spec_query": [
        "规格参数是多少", "这个型号的尺寸", "什么材质的",
        "包装数量是多少", "技术参数有哪些", "重量多少",
        "产品规格说明", "详细参数", "型号规格",
    ],
    "product_inquiry": [
        "你们有什么产品", "有哪些型号可选", "有没有消融电极",
        "推荐一款适合手术室的产品", "介绍一下产品系列",
        "有什么手术耗材", "你们卖什么医疗器械",
    ],
    "department_fit": [
        "ICU用什么产品好", "手术室需要哪些耗材",
        "适合重症监护的设备", "儿科用什么型号",
        "急诊科推荐什么产品", "神经外科手术用哪种电极",
        "哪款适合这个科室", "什么科室适合用",
    ],
    "distributor_inquiry": [
        "我想成为经销商", "怎么申请代理", "有合作机会吗",
        "批量采购怎么谈", "区域代理政策是什么", "想了解合作方式",
        "代理商条件是什么",
    ],
    "after_sales": [
        "产品有问题怎么处理", "售后服务怎么联系",
        "想退换货", "产品坏了找谁", "有质量问题",
        "保修期多久", "售后怎么保障",
    ],
    "purchase_intent": [
        "我要购买", "怎么下单", "想买一批", "需要采购",
        "如何订货", "在哪里可以买到", "想订100个",
    ],
}


class SemanticIntentClassifier:
    """
    语义意图分类器。
    启动时懒加载，预计算所有示例句向量；
    推理时用余弦相似度 top-k 均值投票选出最佳意图。
    """

    def __init__(self) -> None:
        # intent -> (n_examples, dim) numpy array
        self._example_vecs: dict[str, np.ndarray] = {}
        self._loaded = False

    def _ensure_loaded(self) -> None:
        if self._loaded:
            return
        try:
            from app.knowledge.embeddings import embedding_model
            for intent, examples in INTENT_EXAMPLES.items():
                vecs = embedding_model.encode(examples, normalize=True)
                self._example_vecs[intent] = vecs
            self._loaded = True
            logger.info(
                "语义意图分类器加载完成，%d 种意图，共 %d 条示例",
                len(self._example_vecs),
                sum(v.shape[0] for v in self._example_vecs.values()),
            )
        except Exception as exc:
            logger.warning("语义意图分类器加载失败（将 fallback 到关键词规则）：%s", exc)

    def classify(self, text: str, top_k: int = 3) -> tuple[str, float]:
        """
        返回 (intent, confidence)。
        confidence < 0.45 时外部应 fallback 到关键词规则。
        """
        self._ensure_loaded()
        if not self._loaded or not self._example_vecs:
            return "general_inquiry", 0.0

        from app.knowledge.embeddings import embedding_model
        query_vec = embedding_model.encode_query(text, normalize=True)  # (dim,)

        scores: dict[str, float] = {}
        for intent, vecs in self._example_vecs.items():
            sims = vecs @ query_vec                        # (n,)
            k = min(top_k, len(sims))
            scores[intent] = float(np.sort(sims)[-k:].mean())

        best_score = max(scores.values())

        # 分差 < 0.05 的候选，按业务优先级解歧
        candidates = [
            (intent, s) for intent, s in scores.items()
            if best_score - s < 0.05
        ]
        candidates.sort(key=lambda x: (INTENT_PRIORITY.get(x[0], 99), -x[1]))
        best_intent = candidates[0][0]

        return best_intent, round(best_score, 3)

    @property
    def is_ready(self) -> bool:
        return self._loaded


# 模块级单例
semantic_classifier = SemanticIntentClassifier()
