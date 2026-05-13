"""
Step 4：微调 BERT 做意图分类。

学习要点：
- BertForSequenceClassification：BERT + 分类头（线性层）
- 训练循环：forward → loss → backward → optimizer.step
- 学习率、epoch、batch size 对结果的影响
- 加权 loss 处理类别不平衡
- 在验证集上选最好的 checkpoint

运行：python step4_finetune.py
"""

import json
import os
import time

import torch
import torch.nn as nn
from torch.utils.data import DataLoader
from transformers import BertForSequenceClassification, BertTokenizer, get_linear_schedule_with_warmup
from collections import Counter

# ── 配置 ──────────────────────────────────────────────────────────────────────

MODEL_NAME   = "bert-base-chinese"
MAX_LENGTH   = 64
BATCH_SIZE   = 8
EPOCHS       = 8           # 小数据集多跑几轮
LEARNING_RATE = 2e-5       # BERT 微调的典型学习率（1e-5 ~ 5e-5）
NUM_CLASSES  = 8
WARMUP_RATIO = 0.1         # 前10%步骤线性升温，避免开始就更新太猛

DATA_DIR   = os.path.join(os.path.dirname(__file__), "data")
SPLIT_PATH = os.path.join(DATA_DIR, "split.json")
SAVE_DIR   = os.path.join(os.path.dirname(__file__), "saved_model")

INTENT_TO_ID = {
    "purchase_order": 0, "product_price_inquiry": 1,
    "logistics_query": 2, "qualification_bidding": 3,
    "after_sales": 4, "contact": 5, "spam_ad": 6, "usage_fault": 7,
}
ID_TO_INTENT = {v: k for k, v in INTENT_TO_ID.items()}

# ── Dataset（从 step3 复制，保持独立）──────────────────────────────────────────

from torch.utils.data import Dataset

class IntentDataset(Dataset):
    def __init__(self, samples, tokenizer, max_length=64):
        self.tokenizer  = tokenizer
        self.max_length = max_length
        self.texts      = [s["text"]  for s in samples]
        self.labels     = [int(s["label"]) for s in samples]

    def __len__(self):
        return len(self.texts)

    def __getitem__(self, idx):
        enc = self.tokenizer(
            self.texts[idx],
            max_length=self.max_length,
            padding="max_length",
            truncation=True,
            return_tensors="pt",
        )
        return {
            "input_ids":      enc["input_ids"].squeeze(0),
            "attention_mask": enc["attention_mask"].squeeze(0),
            "labels":         torch.tensor(self.labels[idx], dtype=torch.long),
        }

# ── 工具函数 ───────────────────────────────────────────────────────────────────

def compute_accuracy(logits: torch.Tensor, labels: torch.Tensor) -> float:
    preds = logits.argmax(dim=-1)
    return (preds == labels).float().mean().item()


def make_class_weights(samples: list[dict]) -> torch.Tensor:
    """
    计算加权 loss 的类别权重。
    weight[i] = 总样本数 / (类别数 × 类i样本数)
    稀少类 → 权重大 → loss 贡献更大 → 模型被迫关注稀少类
    """
    counter = Counter(int(s["label"]) for s in samples)
    total   = sum(counter.values())
    weights = []
    for i in range(NUM_CLASSES):
        cnt = counter.get(i, 1)
        weights.append(total / (NUM_CLASSES * cnt))
    return torch.tensor(weights, dtype=torch.float)


# ── 主流程 ─────────────────────────────────────────────────────────────────────

def main():
    print("Step 4：微调 BERT\n")

    # 1. 加载数据划分
    if not os.path.exists(SPLIT_PATH):
        print("错误：找不到 data/split.json，请先运行 step3_dataset.py")
        return

    with open(SPLIT_PATH, encoding="utf-8") as f:
        splits = json.load(f)
    train_data = splits["train"]
    val_data   = splits["val"]
    print(f"训练集：{len(train_data)} 条 | 验证集：{len(val_data)} 条")

    # 2. 加载 tokenizer
    print(f"\n加载 tokenizer & 模型：{MODEL_NAME}")
    tokenizer = BertTokenizer.from_pretrained(MODEL_NAME)

    # 3. 构建 DataLoader
    train_dataset = IntentDataset(train_data, tokenizer, MAX_LENGTH)
    val_dataset   = IntentDataset(val_data,   tokenizer, MAX_LENGTH)
    train_loader  = DataLoader(train_dataset, batch_size=BATCH_SIZE, shuffle=True)
    val_loader    = DataLoader(val_dataset,   batch_size=BATCH_SIZE, shuffle=False)

    # 4. 加载模型
    # BertForSequenceClassification = BERT + 线性分类层(768 → num_labels)
    model = BertForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=NUM_CLASSES,
        # 忽略 "某些权重未被使用" 的警告（分类头是随机初始化的，属正常）
        ignore_mismatched_sizes=True,
    )
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    print(f"\n使用设备：{device}")
    if device.type == "cpu":
        print("  (CPU 训练较慢，8 个 epoch 大约需要 5-15 分钟，请耐心等待)")

    # 5. 加权 Loss（处理类别不平衡）
    class_weights = make_class_weights(train_data).to(device)
    loss_fn = nn.CrossEntropyLoss(weight=class_weights)
    print(f"\n各类别权重（稀少类权重更大）：")
    for i, w in enumerate(class_weights.tolist()):
        print(f"  [{i}] {ID_TO_INTENT[i]:<25} weight={w:.2f}")

    # 6. 优化器 + 学习率调度
    optimizer = torch.optim.AdamW(model.parameters(), lr=LEARNING_RATE, weight_decay=0.01)
    total_steps  = len(train_loader) * EPOCHS
    warmup_steps = int(total_steps * WARMUP_RATIO)
    scheduler = get_linear_schedule_with_warmup(
        optimizer,
        num_warmup_steps=warmup_steps,
        num_training_steps=total_steps,
    )
    print(f"\n总训练步数：{total_steps}（warmup {warmup_steps} 步）")

    # 7. 训练循环
    print(f"\n{'='*55}")
    print(f"  开始训练（{EPOCHS} epochs）")
    print(f"{'='*55}\n")

    best_val_acc  = 0.0
    best_epoch    = 0

    for epoch in range(1, EPOCHS + 1):
        # ── 训练阶段 ──
        model.train()
        total_loss = 0.0
        total_acc  = 0.0
        t0 = time.time()

        for batch in train_loader:
            input_ids      = batch["input_ids"].to(device)
            attention_mask = batch["attention_mask"].to(device)
            labels         = batch["labels"].to(device)

            # Forward pass：模型计算 logits
            outputs = model(input_ids=input_ids, attention_mask=attention_mask)
            logits  = outputs.logits          # shape: (batch, num_classes)

            # 计算 loss
            loss = loss_fn(logits, labels)

            # Backward pass：计算梯度
            optimizer.zero_grad()
            loss.backward()

            # 梯度裁剪：防止梯度爆炸
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)

            # 更新参数
            optimizer.step()
            scheduler.step()

            total_loss += loss.item()
            total_acc  += compute_accuracy(logits.detach(), labels)

        avg_train_loss = total_loss / len(train_loader)
        avg_train_acc  = total_acc  / len(train_loader)

        # ── 验证阶段 ──
        model.eval()
        val_acc = 0.0
        with torch.no_grad():
            for batch in val_loader:
                input_ids      = batch["input_ids"].to(device)
                attention_mask = batch["attention_mask"].to(device)
                labels         = batch["labels"].to(device)
                outputs = model(input_ids=input_ids, attention_mask=attention_mask)
                val_acc += compute_accuracy(outputs.logits, labels)
        avg_val_acc = val_acc / len(val_loader)

        elapsed = time.time() - t0
        print(f"Epoch {epoch:2d}/{EPOCHS}  "
              f"train_loss={avg_train_loss:.4f}  "
              f"train_acc={avg_train_acc:.3f}  "
              f"val_acc={avg_val_acc:.3f}  "
              f"({elapsed:.0f}s)")

        # 保存最优模型
        if avg_val_acc > best_val_acc:
            best_val_acc = avg_val_acc
            best_epoch   = epoch
            os.makedirs(SAVE_DIR, exist_ok=True)
            model.save_pretrained(SAVE_DIR)
            tokenizer.save_pretrained(SAVE_DIR)

    print(f"\n✓ 训练完成！最优 val_acc={best_val_acc:.3f}（Epoch {best_epoch}）")
    print(f"✓ 模型已保存：{SAVE_DIR}/")
    print(f"\n理解训练曲线：")
    print(f"  - train_loss 应持续下降")
    print(f"  - val_acc 先升后可能下降（过拟合），这对 127 条数据很正常")
    print(f"  - 我们保存 val_acc 最高的 checkpoint，而不是最后一个 epoch")
    print(f"\n下一步：python step5_evaluate.py")


if __name__ == "__main__":
    main()
