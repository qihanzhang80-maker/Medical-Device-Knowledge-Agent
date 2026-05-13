"""
LangChain PromptTemplate 集合。
所有回答模板集中在此文件，方便业务人员调整话术。
"""
from langchain_core.prompts import PromptTemplate

# 通用产品问答模板
PRODUCT_ANSWER_TEMPLATE = PromptTemplate(
    input_variables=["context", "question", "entities"],
    template="""你是丹美医疗的专业客服助手，基于以下知识库内容回答客户问题。

知识库内容：
{context}

客户问题：{question}
识别到的实体：{entities}

回答要求：
1. 直接回答问题，简洁专业
2. 如涉及产品，列出：产品名称、型号、关键参数
3. 如涉及资质，提供注册证号和有效期
4. 库存状态直接说明（有现货/库存紧张/暂时缺货）
5. 不确定时说"暂未查询到准确信息，建议联系专属客服了解详情"
6. 使用简洁的中文，不要出现 markdown 符号

回答：""",
)

# 规格参数查询模板
SPEC_ANSWER_TEMPLATE = PromptTemplate(
    input_variables=["context", "model_name"],
    template="""请根据以下信息，提供 {model_name} 型号的详细规格参数。

产品信息：
{context}

请按以下格式输出：
型号：{model_name}
规格参数：（逐项列出）
材质：
包装规格：
库存状态：

如无相关信息，请说明"暂未查询到该型号信息"。""",
)

# 资质查询模板
QUALIFICATION_ANSWER_TEMPLATE = PromptTemplate(
    input_variables=["context", "product_name"],
    template="""请根据以下信息，提供{product_name}的资质证书信息。

资质信息：
{context}

请按以下格式输出（信息不全时只输出有的部分）：
注册证号：
生产许可证：
有效期至：
认证情况：

如无相关资质信息，请说明"暂未查询到相关资质，建议联系客服获取最新证书"。""",
)

# 价格查询模板（固定提示人工跟进）
PRICE_ANSWER_TEMPLATE = PromptTemplate(
    input_variables=["product_info"],
    template="""感谢您询问{product_info}的价格信息。

由于产品价格受采购数量、渠道类别、所在区域等多种因素影响，无法在线直接报价。

我们已记录您的咨询，专属销售顾问将在1个工作日内与您联系，为您提供准确报价方案。

如需加急，欢迎直接拨打我们的销售热线。""",
)

# 无匹配结果模板
NO_MATCH_TEMPLATE = """暂未查询到您问题的准确信息。

可能的原因：
• 产品型号或名称有误，请确认后重新查询
• 该产品信息暂未录入知识库

建议您联系专属客服了解详情，我们将为您提供专业解答。已将您的问题标记为待跟进。"""

# 经销商咨询模板
DISTRIBUTOR_TEMPLATE = """感谢您对丹美医疗产品的关注！

经销商合作及批发价格需根据以下因素综合评估：
• 采购品类和数量
• 合作区域
• 经销资质

已将您的咨询转交专属销售团队，将在1个工作日内与您联系，探讨合作可能。"""
