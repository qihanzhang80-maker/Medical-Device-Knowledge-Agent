"""
Step 3：构建 PyTorch Dataset，理解数据如何进入 BERT。

学习要点：
- Dataset 是 PyTorch 的数据容器（__len__ + __getitem__）
- DataLoader 负责批量取数据、打乱顺序
- 训练集 / 验证集 / 测试集的划分逻辑
- 类别不平衡时的处理思路

运行：python step3_dataset.py
（需先运行 step1_read_data.py 生成 data/corpus.csv）
"""

import csv
import os
import random
from collections import Counter

import torch
from torch.utils.data import Dataset, DataLoader
from transformers import BertTokenizer

random.seed(42)
torch.manual_seed(42)

MODEL_NAME  = "bert-base-chinese"
MAX_LENGTH  = 64
BATCH_SIZE  = 8
CSV_PATH    = os.path.join(os.path.dirname(__file__), "data", "corpus.csv")

INTENT_TO_ID = {
    "purchase_order": 0, "product_price_inquiry": 1,
    "logistics_query": 2, "qualification_bidding": 3,
    "after_sales": 4, "contact": 5, "spam_ad": 6, "usage_fault": 7,
}
ID_TO_INTENT = {v: k for k, v in INTENT_TO_ID.items()}


# ── Dataset 定义 ───────────────────────────────────────────────────────────────

class IntentDataset(Dataset):
    """
    把 (文本, 标签) 列表包装成 PyTorch Dataset。

    PyTorch 要求 Dataset 实现两个方法：
    - __len__()：返回样本总数
    - __getitem__(idx)：返回第 idx 个样本的 tensor
    """

    def __init__(self, samples: list[dict], tokenizer: BertTokenizer, max_length: int = 64):
        self.tokenizer  = tokenizer
        self.max_length = max_length
        self.texts      = [s["text"]  for s in samples]
        self.labels     = [s["label"] for s in samples]

    def __len__(self) -> int:
        return len(self.texts)

    def __getitem__(self, idx: int) -> dict:
        # 把第 idx 条文本编码成 BERT 需要的格式
        encoding = self.tokenizer(
            self.texts[idx],
            max_length=self.max_length,
            padding="max_length",   # 统一补齐到 max_length
            truncation=True,
            return_tensors="pt",
        )
        return {
            # squeeze(0)：去掉 batch 维度，从 [1, 64] → [64]
            "input_ids":      encoding["input_ids"].squeeze(0),
            "attention_mask": encoding["attention_mask"].squeeze(0),
            "labels":         torch.tensor(self.labels[idx], dtype=torch.long),
        }


# ── 数据划分 ───────────────────────────────────────────────────────────────────

def load_csv(path: str) -> list[dict]:
    with open(path, encoding="utf-8-sig") as f:
        return [
            {"text": r["text"], "label": int(r["label"]), "intent": r["intent"]}
            for r in csv.DictReader(f)
        ]


def stratified_split(
    samples: list[dict],
    train_ratio: float = 0.7,
    val_ratio: float   = 0.15,
    # test_ratio 自动取剩余 0.15
) -> tuple[list, list, list]:
    """
    分层切分：每类按比例划分，确保三个集合都包含所有类别。

    为什么要分层？
    如果随机切，小类（spam_ad 只有 5 条）可能全进训练集，
    导致验证集/测试集里没有这个类，评估结果失真。
    """
    from collections import defaultdict
    by_intent: dict[str, list] = defaultdict(list)
    for s in samples:
        by_intent[s["intent"]].append(s)

    train, val, test = [], [], []
    for intent, items in by_intent.items():
        random.shuffle(items)
        n = len(items)
        n_train = max(1, int(n * train_ratio))
        n_val   = max(1, int(n * val_ratio))
        train.extend(items[:n_train])
        val.extend(items[n_train:n_train + n_val])
        test.extend(items[n_train + n_val:])

    return train, val, test


# ── 主流程 ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Step 3：构建 PyTorch Dataset\n")

    # 1. 加载数据
    if not os.path.exists(CSV_PATH):
        print("错误：找不到 data/corpus.csv，请先运行 step1_read_data.py")
        exit(1)

    all_samples = load_csv(CSV_PATH)
    print(f"总样本：{len(all_samples)} 条")

    # 2. 分层切分
    train_data, val_data, test_data = stratified_split(all_samples)
    print(f"训练集：{len(train_data)} 条 | 验证集：{len(val_data)} 条 | 测试集：{len(test_data)} 条")

    # 保存切分结果（step4_finetune.py 会用到）
    import json
    split_path = os.path.join(os.path.dirname(__file__), "data", "split.json")
    with open(split_path, "w", encoding="utf-8") as f:
        json.dump({"train": train_data, "val": val_data, "test": test_data}, f, ensure_ascii=False)
    print(f"切分结果已保存：{split_path}")

    # 3. 加载 tokenizer
    print(f"\n加载 tokenizer：{MODEL_NAME}")
    tokenizer = BertTokenizer.from_pretrained(MODEL_NAME)

    # 4. 构建 Dataset
    train_dataset = IntentDataset(train_data, tokenizer, MAX_LENGTH)
    print(f"\n训练集 Dataset 已建立，共 {len(train_dataset)} 条")

    # 5. 查看单个样本的结构
    print("\n" + "=" * 55)
    print("【单个样本的结构】")
    print("=" * 55)
    sample = train_dataset[0]
    print(f"\n文本：{train_data[0]['text']}")
    print(f"意图：{train_data[0]['intent']}")
    print(f"\n编码后的张量：")
    print(f"  input_ids      shape: {sample['input_ids'].shape}  → {MAX_LENGTH} 个 token ID")
    print(f"  attention_mask shape: {sample['attention_mask'].shape}  → {MAX_LENGTH} 个 0/1")
    print(f"  labels         shape: {sample['labels'].shape}   → 单个整数（类别 ID）")
    print(f"\n  input_ids 前10个：{sample['input_ids'][:10].tolist()}")
    print(f"  attention_mask  ：{sample['attention_mask'].tolist()}")
    print(f"  label           ：{sample['labels'].item()} ({train_data[0]['intent']})")

    # 6. DataLoader
    print("\n" + "=" * 55)
    print("【DataLoader：批量取数据】")
    print("=" * 55)
    loader = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
    batch  = next(iter(loader))
    print(f"\n一个 batch（batch_size={BATCH_SIZE}）的形状：")
    print(f"  input_ids      : {batch['input_ids'].shape}    → (batch, seq_len)")
    print(f"  attention_mask : {batch['attention_mask'].shape}    → (batch, seq_len)")
    print(f"  labels         : {batch['labels'].shape}           → (batch,)")
    print(f"\n  本 batch 的标签：{batch['labels'].tolist()}")
    print(f"  对应意图：{[ID_TO_INTENT[i.item()] for i in batch['labels']]}")

    # 7. 类别不平衡说明
    print("\n" + "=" * 55)
    print("【类别不平衡问题】")
    print("=" * 55)
    train_counter = Counter(s["intent"] for s in train_data)
    print(f"\n训练集各类数量：")
    for intent, cnt in sorted(train_counter.items(), key=lambda x: -x[1]):
        bar = "█" * cnt
        print(f"  {intent:<25} {cnt:>2} 条  {bar}")
    print(f"""
处理不平衡的常见方法：
  1. 过采样（Oversampling）：复制少数类样本
  2. 欠采样（Undersampling）：减少多数类样本
  3. 加权损失（Weighted Loss）：少数类的 loss 权重更大 ← step4 会用这个
  4. 数据增强：用 Qwen 生成更多少数类样本（我们已经做过了）
""")

    print("下一步：python step4_finetune.py")
    print("  → 把 Dataset 送进 BERT，开始微调训练")
