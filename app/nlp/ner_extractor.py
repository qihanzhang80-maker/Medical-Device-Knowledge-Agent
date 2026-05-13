from dataclasses import dataclass, field
from app.nlp.patterns import (
    PRODUCT_KEYWORDS,
    PRODUCT_ALIASES,
    DEPARTMENT_ALIASES,
    MODEL_PATTERN,
    REGISTRATION_PATTERN,
    PRICE_PATTERN,
    QUANTITY_PATTERN,
)


@dataclass
class EntityResult:
    product_names: list[str] = field(default_factory=list)
    standard_product_names: list[str] = field(default_factory=list)
    model_numbers: list[str] = field(default_factory=list)
    registration_numbers: list[str] = field(default_factory=list)
    departments: list[str] = field(default_factory=list)
    price_mentions: list[str] = field(default_factory=list)
    quantities: list[int] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "product_names": self.product_names,
            "standard_product_names": self.standard_product_names,
            "model_numbers": self.model_numbers,
            "registration_numbers": self.registration_numbers,
            "departments": self.departments,
            "price_mentions": self.price_mentions,
            "quantities": self.quantities,
        }


class NERExtractor:
    """
    医疗器械文本 NER：字典规则 + LLM 增强双路融合。
    - 规则路径：基于 PRODUCT_KEYWORDS 字典和正则，速度快、精度高。
    - LLM 路径：规则路径完全未命中时，调用 Qwen 提取非标准表达的实体。
    支持：产品名（含别名归一化）、型号、注册证号、科室、价格、数量。
    """

    def __init__(self) -> None:
        # 按长度降序排列，优先匹配最长词（最长匹配原则）
        self._product_kws = sorted(PRODUCT_KEYWORDS, key=len, reverse=True)

    def extract(self, text: str) -> EntityResult:
        result = EntityResult()

        result.product_names = self._extract_product_names(text)
        result.standard_product_names = self._normalize_products(result.product_names)
        result.model_numbers = self._extract_model_numbers(text)
        result.registration_numbers = self._extract_registration_numbers(text)
        result.departments = self._extract_departments(text)
        result.price_mentions = self._extract_prices(text)
        result.quantities = self._extract_quantities(text)

        return result

    async def extract_with_llm(self, text: str) -> EntityResult:
        """
        LLM 增强版提取：先执行规则 NER，若产品名和型号均未命中，
        则调用 Qwen 做结构化实体抽取，覆盖口语化/非标准表达。
        """
        result = self.extract(text)
        if result.standard_product_names or result.model_numbers:
            return result  # 规则路径已命中，无需 LLM

        try:
            llm_entities = await self._llm_extract(text)
            if llm_entities.get("products"):
                result.product_names.extend(llm_entities["products"])
                result.standard_product_names = self._normalize_products(result.product_names)
            if llm_entities.get("models"):
                result.model_numbers.extend(llm_entities["models"])
            if llm_entities.get("departments"):
                result.departments.extend(
                    d for d in llm_entities["departments"] if d not in result.departments
                )
        except Exception:
            pass  # LLM 失败不影响主流程

        return result

    async def _llm_extract(self, text: str) -> dict:
        """调用 Qwen 从文本中提取医疗器械相关实体，返回结构化 dict。"""
        import httpx, json as _json
        from app.config import settings
        if settings.llm_provider != "qwen" or not settings.qwen_api_key:
            return {}

        prompt = (
            "从以下医疗器械客户问题中提取实体，以 JSON 格式输出，"
            "字段：products（产品名列表）、models（型号列表）、departments（科室列表）。"
            "若某字段无内容输出空列表。只输出 JSON，不要其他说明。\n\n"
            f"问题：{text}"
        )
        async with httpx.AsyncClient(timeout=10.0, trust_env=False) as client:
            resp = await client.post(
                "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
                headers={"Authorization": f"Bearer {settings.qwen_api_key}",
                         "Content-Type": "application/json"},
                json={"model": settings.qwen_model,
                      "messages": [{"role": "user", "content": prompt}],
                      "temperature": 0, "max_tokens": 200},
            )
            raw = resp.json()["choices"][0]["message"]["content"].strip()
            # 去掉可能的 markdown 代码块
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            return _json.loads(raw)

    def _extract_product_names(self, text: str) -> list[str]:
        found = []
        for kw in self._product_kws:
            if kw in text and kw not in found:
                found.append(kw)
        # 检查别名
        for alias, std in PRODUCT_ALIASES.items():
            if alias in text and std not in found:
                found.append(alias)
        return found

    def _normalize_products(self, names: list[str]) -> list[str]:
        normalized = []
        for name in names:
            std = PRODUCT_ALIASES.get(name, name)
            if std not in normalized:
                normalized.append(std)
        return normalized

    def _extract_model_numbers(self, text: str) -> list[str]:
        return list(dict.fromkeys(MODEL_PATTERN.findall(text)))

    def _extract_registration_numbers(self, text: str) -> list[str]:
        return list(dict.fromkeys(REGISTRATION_PATTERN.findall(text)))

    def _extract_departments(self, text: str) -> list[str]:
        found = []
        for alias, std in DEPARTMENT_ALIASES.items():
            if alias in text and std not in found:
                found.append(std)
        return found

    def _extract_prices(self, text: str) -> list[str]:
        return list(dict.fromkeys(PRICE_PATTERN.findall(text)))

    def _extract_quantities(self, text: str) -> list[int]:
        matches = QUANTITY_PATTERN.findall(text)
        return [int(m) for m in matches if m.isdigit()]
