"""
Step 2：了解 BERT 的 Tokenizer。

学习要点：
- BERT 不直接处理文字，先把文字转成"token ID"（整数序列）
- [CLS] 和 [SEP] 是 BERT 的特殊符号
- attention_mask 告诉模型哪些位置是真实文本，哪些是填充
- max_length 和 padding 的作用

运行：python step2_tokenizer.py
"""

from transformers import BertTokenizer

MODEL_NAME = "bert-base-chinese"

print("Step 2：了解 BERT Tokenizer\n")
print(f"加载模型：{MODEL_NAME}")
print("（首次运行会从 HuggingFace 下载，约 400MB，请耐心等待）\n")

tokenizer = BertTokenizer.from_pretrained(MODEL_NAME)

print("=" * 55)
print("【实验 1】一句话是怎么被分词的？")
print("=" * 55)

text = "怎么下单？"
tokens = tokenizer.tokenize(text)
print(f"\n原始文本：{text}")
print(f"分词结果：{tokens}")
print(f"\n中文 BERT 是字粒度的——每个汉字是一个 token。")
print(f"英文 BERT 用 WordPiece，会把单词拆成更小的片段。")

print("\n" + "=" * 55)
print("【实验 2】完整编码（包含 [CLS] 和 [SEP]）")
print("=" * 55)

encoding = tokenizer(text, return_tensors="pt")
print(f"\n原始文本：{text}")
print(f"input_ids    ：{encoding['input_ids'].tolist()}")
print(f"attention_mask：{encoding['attention_mask'].tolist()}")
print(f"\n解释：")
print(f"  input_ids[0]  = {tokenizer.cls_token_id}  → [CLS]（句子开始标记）")
print(f"  input_ids[-1] = {tokenizer.sep_token_id}  → [SEP]（句子结束标记）")
print(f"  中间的每个数字对应词表里的一个字")

# 反向查询：ID → 字
ids = encoding['input_ids'][0].tolist()
decoded = [tokenizer.convert_ids_to_tokens([i])[0] for i in ids]
print(f"\n  ID → Token 对照：")
for token_id, token in zip(ids, decoded):
    print(f"    {token_id:6d} → {token}")

print("\n" + "=" * 55)
print("【实验 3】批量编码 + Padding（实际训练时的样子）")
print("=" * 55)

texts = [
    "怎么下单？",
    "有注册证吗？",
    "这款单极消融电极适合什么手术场景？",  # 更长的句子
]
batch = tokenizer(
    texts,
    padding=True,         # 短句子用 [PAD] 补齐到最长
    truncation=True,      # 超过 max_length 的截断
    max_length=64,        # BERT 最大支持 512，实际用 64 够了
    return_tensors="pt",
)
print(f"\n三句话一起编码：")
for i, text in enumerate(texts):
    ids = batch['input_ids'][i].tolist()
    mask = batch['attention_mask'][i].tolist()
    real_len = sum(mask)  # mask=1 的位置是真实 token
    print(f"\n  句子 {i+1}：{text}")
    print(f"  真实长度：{real_len} tokens（含 [CLS][SEP]）")
    print(f"  填充后长度：{len(ids)} tokens")
    print(f"  attention_mask：{mask[:real_len]}{'[0]*'+str(len(ids)-real_len) if len(ids)>real_len else ''}")

print(f"\n⚡ 关键理解：")
print(f"  - padding=True：短句补 0，让同一批次的句子等长，才能堆成矩阵")
print(f"  - attention_mask=1：让模型关注这个位置")
print(f"  - attention_mask=0：[PAD] 填充，让模型忽略这个位置")

print("\n" + "=" * 55)
print("【实验 4】[CLS] token 的作用")
print("=" * 55)
print("""
BERT 处理完一句话后，每个位置都有一个 768 维向量。

  [CLS] 怎  么  下  单  ？  [SEP]
    ↓    ↓   ↓   ↓   ↓   ↓   ↓
  v0   v1  v2  v3  v4  v5  v6   ← 每个都是 768 维

做分类任务时，只取 v0（[CLS] 对应的向量）。
为什么？因为 BERT 预训练时专门设计 [CLS] 来汇聚整句的语义。

  v0 (768维) → 线性层 W(768×8) → logits(8维) → softmax → 概率
""")

print("下一步：python step3_dataset.py")
print("  → 把文本 + 标签包装成 PyTorch Dataset，送进模型")
