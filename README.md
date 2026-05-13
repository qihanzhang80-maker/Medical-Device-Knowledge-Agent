# 医疗器械知识库企业微信智能问答系统

基于 FastAPI + MySQL + FAISS + LangChain RAG + 企业微信的医疗器械产品咨询与经销商支持平台。

## 功能特性

- 产品/型号/资质/FAQ 四维知识库（MySQL 结构化存储）
- FAISS 向量检索 + SQL 双路检索融合
- 意图识别（关键词规则，预留 BERT 接口）
- NER 实体抽取（产品名、型号、科室、注册证号）
- LLM 可选（配置 OpenAI/Anthropic Key 即可启用，不配置使用模板回答）
- 企业微信消息回调（支持加密模式）
- 人工跟进自动标记（价格/经销商/售后/无命中等场景）
- 完整 FastAPI 接口 + Swagger 文档

## 技术栈

| 模块 | 技术选型 |
|------|---------|
| Web 框架 | FastAPI + Uvicorn |
| 数据库 | MySQL 8.0+ |
| ORM | SQLAlchemy 2.0（异步） |
| 向量检索 | FAISS-CPU |
| 嵌入模型 | paraphrase-multilingual-MiniLM-L12-v2 |
| RAG 框架 | LangChain |
| LLM（可选）| OpenAI GPT / Anthropic Claude |
| 企业微信 | 应用消息回调（AES 加密） |
| 配置管理 | pydantic-settings + .env |

---

## 快速启动

### 1. 环境准备

```bash
# 克隆/进入项目目录
cd "d:\Danmei\Medical Device Knowledge Agent"

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境变量

```bash
copy .env.example .env
```

编辑 `.env`，至少填写 MySQL 数据库配置：

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=medical_device_kb
```

其他配置（企业微信、LLM）可选，不配置系统仍可正常运行。

### 3. 初始化数据库

```bash
python scripts/init_db.py
```

### 4. 导入示例数据

```bash
python scripts/seed_data.py
```

导入内容：
- 4 类产品（输液器、监护仪、注射器、吸痰管）
- 9 个型号
- 4 条资质记录
- 10 条 FAQ

### 5. 构建向量索引

```bash
python scripts/build_index.py
```

首次运行会下载嵌入模型（~117MB），之后加载缓存。

### 6. 启动服务

```bash
uvicorn app.main:app --reload --port 8000
```

访问 Swagger 文档：http://localhost:8000/docs

---

## API 接口

### 问答接口

```bash
POST /api/chat/query
```

**请求示例（7个典型问题）：**

```bash
# 1. 产品咨询
curl -X POST http://localhost:8000/api/chat/query \
  -H "Content-Type: application/json" \
  -d '{"question": "你们有一次性使用输液器吗？"}'

# 2. 规格查询
curl -X POST http://localhost:8000/api/chat/query \
  -H "Content-Type: application/json" \
  -d '{"question": "A100 型号的规格是多少？"}'

# 3. 价格咨询（触发人工跟进）
curl -X POST http://localhost:8000/api/chat/query \
  -H "Content-Type: application/json" \
  -d '{"question": "这款产品多少钱？"}'

# 4. 资质查询
curl -X POST http://localhost:8000/api/chat/query \
  -H "Content-Type: application/json" \
  -d '{"question": "有没有注册证？"}'

# 5. 科室适用查询
curl -X POST http://localhost:8000/api/chat/query \
  -H "Content-Type: application/json" \
  -d '{"question": "适合ICU使用的监护设备有哪些？"}'

# 6. 库存查询
curl -X POST http://localhost:8000/api/chat/query \
  -H "Content-Type: application/json" \
  -d '{"question": "这个型号还有库存吗？"}'

# 7. 经销商咨询（触发人工跟进）
curl -X POST http://localhost:8000/api/chat/query \
  -H "Content-Type: application/json" \
  -d '{"question": "我是经销商，想了解批发价格。"}'
```

**示例返回（科室查询）：**

```json
{
  "answer": "我们针对ICU场景的监护设备主要推荐：\n\n【多参数监护仪 M500】\n• 监测参数：ECG、SpO2、NIBP、体温、呼吸\n...",
  "needs_followup": false,
  "followup_reason": null,
  "intent": "department_fit",
  "confidence": 0.88,
  "matched_sources": [{"product_ids": [2], "variant_ids": [4, 5], ...}]
}
```

**示例返回（价格咨询，触发跟进）：**

```json
{
  "answer": "感谢您询问该产品的价格信息。由于产品价格受采购数量、渠道类别、所在区域等多种因素影响...",
  "needs_followup": true,
  "followup_reason": "价格查询需人工报价",
  "intent": "price_query",
  "confidence": 0.95,
  "matched_sources": null
}
```

### 知识库管理接口

```bash
# 新增产品
curl -X POST http://localhost:8000/api/kb/products \
  -H "Content-Type: application/json" \
  -d '{"name":"新产品","standard_name":"新产品标准名","category":"耗材","status":"active"}'

# 查询产品列表
curl "http://localhost:8000/api/kb/products?skip=0&limit=10"

# 新增 FAQ
curl -X POST http://localhost:8000/api/kb/faqs \
  -H "Content-Type: application/json" \
  -d '{"question":"示例问题","answer":"示例答案","tags":["标签1"]}'

# 重建向量索引（新增数据后需执行）
curl -X POST http://localhost:8000/api/kb/rebuild-index
```

### 咨询记录接口

```bash
# 查看全部记录
curl "http://localhost:8000/api/logs/conversations?limit=20"

# 只看待人工跟进的记录
curl "http://localhost:8000/api/logs/conversations?needs_followup=true"
```

### 企业微信接口

```bash
# URL 验证（GET，由企业微信服务器发起）
GET /api/wecom/callback?msg_signature=xxx&timestamp=xxx&nonce=xxx&echostr=xxx

# 消息回调（POST，由企业微信服务器发起）
POST /api/wecom/callback?msg_signature=xxx&timestamp=xxx&nonce=xxx
```

### 系统健康检查

```bash
curl http://localhost:8000/health
```

```json
{
  "status": "ok",
  "env": "development",
  "vector_index_ready": true,
  "llm_provider": "none"
}
```

---

## 目录结构

```
.
├── app/
│   ├── main.py                    # FastAPI 应用入口
│   ├── config.py                  # 配置管理
│   ├── database.py                # 数据库连接
│   ├── models/                    # SQLAlchemy ORM 模型
│   │   ├── product.py             # products 表
│   │   ├── model_variant.py       # models 表
│   │   ├── qualification.py       # qualifications 表
│   │   ├── faq.py                 # faqs 表
│   │   └── conversation.py        # conversations 表
│   ├── schemas/                   # Pydantic 请求/响应 Schema
│   ├── crud/                      # 数据库 CRUD 操作
│   ├── nlp/                       # NLP 模块
│   │   ├── patterns.py            # 规则定义（主要维护点）
│   │   ├── intent_recognizer.py   # 意图识别
│   │   ├── ner_extractor.py       # 实体抽取
│   │   └── bert_stub.py           # BERT 接口（预留）
│   ├── knowledge/                 # 知识库模块
│   │   ├── embeddings.py          # 嵌入模型封装
│   │   ├── vector_store.py        # FAISS 向量索引
│   │   └── kb_service.py          # 结构化 SQL 查询
│   ├── rag/                       # RAG 流水线
│   │   ├── prompt_templates.py    # LLM 提示模板
│   │   ├── retriever.py           # 双路检索器
│   │   ├── answer_formatter.py    # 回答格式化
│   │   └── pipeline.py            # RAG 主编排
│   ├── wecom/                     # 企业微信模块
│   │   ├── crypto.py              # 消息加解密
│   │   ├── callback_handler.py    # 回调处理
│   │   └── message_sender.py      # 消息发送
│   ├── services/                  # 业务服务
│   │   ├── followup_service.py    # 人工跟进规则
│   │   ├── index_service.py       # 索引重建
│   │   └── chat_service.py        # 问答编排（核心）
│   └── routers/                   # API 路由
│       ├── chat.py
│       ├── wecom.py
│       ├── knowledge_base.py
│       └── logs.py
├── scripts/
│   ├── init_db.py                 # 建表
│   ├── seed_data.py               # 导入示例数据
│   └── build_index.py             # 构建向量索引
├── data/
│   ├── sample_products.json       # 产品示例数据
│   ├── sample_faqs.json           # FAQ 示例数据
│   └── sample_qualifications.json
├── vector_index/                  # FAISS 索引（运行后生成）
├── .env.example
├── requirements.txt
└── README.md
```

---

## 配置说明

### 启用 LLM（可选）

在 `.env` 中配置：

```env
# OpenAI
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-your-key
OPENAI_MODEL=gpt-4o-mini

# 或 Anthropic
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-your-key
```

不配置时（`LLM_PROVIDER=none`）使用模板回答，系统完全可用。

### 接入企业微信

1. 在企业微信管理后台创建自建应用
2. 配置回调 URL：`https://your-domain.com/api/wecom/callback`
3. 在 `.env` 中填写：

```env
WECOM_TOKEN=your_token
WECOM_ENCODING_AES_KEY=your_43_char_key
WECOM_CORP_ID=your_corp_id
WECOM_AGENT_ID=your_agent_id
WECOM_SECRET=your_agent_secret
```

### 接入真实 BERT 模型（可选）

1. 准备微调好的意图分类模型（HuggingFace 格式）
2. 在 `.env` 中配置：`BERT_MODEL_PATH=./models/your-intent-model`
3. 模型需输出与 `app/nlp/patterns.py` 中 `INTENT_PATTERNS` 键名一致的标签

---

## 人工跟进规则

以下场景自动标记 `needs_followup=true`：

| 场景 | 跟进原因 |
|------|---------|
| 价格咨询 | 价格查询需人工报价 |
| 经销商/批发咨询 | 经销商/批发咨询需人工跟进 |
| 售后投诉 | 售后投诉需人工处理 |
| 知识库无命中 | 知识库无匹配结果 |
| 大量采购（>100件） | 大量采购意向需人工跟进 |
| 普通采购意向 | 采购意向需销售跟进 |

---

## 扩展指南

### 新增产品类别

1. 在 `app/nlp/patterns.py` 中 `PRODUCT_KEYWORDS` 添加关键词
2. 在 `PRODUCT_ALIASES` 中添加口语别名映射
3. 运行 `python scripts/seed_data.py` 导入新数据
4. 调用 `POST /api/kb/rebuild-index` 重建索引

### 新增意图

1. 在 `app/nlp/patterns.py` 中 `INTENT_PATTERNS` 添加新意图和正则
2. 在 `INTENT_PRIORITY` 中设置优先级
3. 在 `app/services/followup_service.py` 中按需添加跟进规则
4. 在 `app/rag/pipeline.py` 的 `_template_answer()` 中添加对应模板回答

### 切换向量数据库

当前支持 FAISS，如需切换 Chroma：

```env
VECTOR_STORE_TYPE=chroma
```

需在 `app/knowledge/vector_store.py` 实现 `ChromaVectorStore` 类。

---

## 依赖版本

见 `requirements.txt`，核心依赖：
- Python 3.11+
- MySQL 8.0+
- FastAPI 0.115
- SQLAlchemy 2.0（异步）
- FAISS-CPU 1.9
- sentence-transformers 3.2
- LangChain 0.3.7
