# BERT 意图识别学习模块

> 独立学习用，与主项目无任何依赖，学完可整目录删除。

## 学习目标

走完一遍用 BERT 做文本分类的完整流程：

```
Excel 数据 → 数据准备 → 了解 Tokenizer → 构建 Dataset
→ 微调 BERT → 评估 → 预测
```

---

## 按步骤运行

```bash
# 进入学习目录
cd bert_learning

# Step 1：从 xlsx 提取样本，了解数据
python step1_read_data.py

# Step 2：了解 BERT 的 Tokenizer 是怎么工作的
python step2_tokenizer.py

# Step 3：构建 PyTorch Dataset，理解数据如何进入模型
python step3_dataset.py

# Step 4：微调 BERT（需要一定时间，GPU 更快）
python step4_finetune.py

# Step 5：评估模型，看 F1、混淆矩阵
python step5_evaluate.py

# Step 6：交互式预测
python step6_predict.py
```

---

## BERT 做意图识别的核心思路

```
输入文本："怎么下单？"
    ↓ Tokenizer
[CLS] 怎 么 下 单 ？ [SEP]
    ↓ BERT 编码（12层 Transformer）
[CLS] 的向量（768维）← 代表整句语义
    ↓ 线性分类层
[0.8, 0.1, 0.05, ...]  ← 8个意图的概率
    ↓ argmax
purchase_order（下单意图）
```

---

## 数据说明

来源：`意图标签体系_丹美医疗.xlsx`（上一级目录）

| 意图 | 样本数 |
|------|--------|
| purchase_order | 22 |
| product_price_inquiry | 21 |
| logistics_query | 21 |
| qualification_bidding | 21 |
| after_sales | 17 |
| contact | 10 |
| spam_ad | 5 |
| usage_fault | 10 |
| **合计** | **127** |

> 127 条对 BERT 来说是小数据集，训练结果会有波动，这是正常的。
> 这个模块的目的是理解流程，不是追求最高精度。

---

## 依赖安装

```bash
pip install transformers torch scikit-learn openpyxl pandas seaborn matplotlib -i https://pypi.tuna.tsinghua.edu.cn/simple
```
