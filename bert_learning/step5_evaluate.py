"""
Step 5：在测试集上评估训练好的 BERT 模型。

学习要点：
- Accuracy vs F1 的区别（类别不平衡时 Accuracy 会误导）
- Precision、Recall、F1 每个的含义
- 混淆矩阵：直观看出模型在哪里混淆
- 与关键词基线(47%)和 sentence-transformers+LR(76%) 对比

运行：python step5_evaluate.py
（需先运行 step4_finetune.py 生成 saved_model/）
"""

import json
import os
from collections import Counter, defaultdict

import torch
from torch.utils.data import DataLoader, Dataset
from transformers import BertForSequenceClassification, BertTokenizer

# ── 配置 ──────────────────────────────────────────────────────────────────────

MAX_LENGTH = 64
BATCH_SIZE = 16
SAVE_DIR   = os.path.join(os.path.dirname(__file__), "saved_model")
SPLIT_PATH = os.path.join(os.path.dirname(__file__), "data", "split.json")

INTENT_TO_ID = {
    "purchase_order": 0, "product_price_inquiry": 1,
    "logistics_query": 2, "qualification_bidding": 3,
    "after_sales": 4, "contact": 5, "spam_ad": 6, "usage_fault": 7,
}
ID_TO_INTENT = {v: k for k, v in INTENT_TO_ID.items()}
INTENTS = list(INTENT_TO_ID.keys())

# ── Dataset ────────────────────────────────────────────────────────────────────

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

# ── 评估指标 ───────────────────────────────────────────────────────────────────

def compute_metrics(y_true: list[int], y_pred: list[int]) -> dict:
    tp = Counter()
    fp = Counter()
    fn = Counter()
    confusion = defaultdict(Counter)

    for true, pred in zip(y_true, y_pred):
        confusion[true][pred] += 1
        if pred == true:
            tp[true] += 1
        else:
            fp[pred] += 1
            fn[true] += 1

    results = {}
    for i in range(len(INTENTS)):
        p = tp[i] / (tp[i] + fp[i]) if (tp[i] + fp[i]) > 0 else 0.0
        r = tp[i] / (tp[i] + fn[i]) if (tp[i] + fn[i]) > 0 else 0.0
        f = 2*p*r / (p+r) if (p+r) > 0 else 0.0
        results[i] = {"precision": p, "recall": r, "f1": f,
                      "support": tp[i] + fn[i]}

    accuracy  = sum(tp.values()) / len(y_true)
    macro_f1  = sum(v["f1"] for v in results.values()) / len(INTENTS)
    return {"per_class": results, "accuracy": accuracy,
            "macro_f1": macro_f1, "confusion": confusion}


def print_report(metrics: dict, y_true: list, y_pred: list, texts: list):
    print(f"\n{'='*60}")
    print(f"  评估报告（测试集）")
    print(f"{'='*60}")
    print(f"\n整体准确率：{metrics['accuracy']*100:.1f}%")
    print(f"宏平均 F1 ：{metrics['macro_f1']:.3f}\n")

    print(f"{'意图':<25} {'P':>6} {'R':>6} {'F1':>6} {'支持':>5}")
    print("-" * 55)
    for i, intent in enumerate(INTENTS):
        m   = metrics["per_class"][i]
        flag = "  ← 注意" if m["f1"] < 0.5 else ""
        print(f"{intent:<25} {m['precision']:>6.3f} {m['recall']:>6.3f} "
              f"{m['f1']:>6.3f} {m['support']:>5}{flag}")

    # 混淆矩阵
    short = [i[:4] for i in INTENTS]
    print(f"\n混淆矩阵（行=真实，列=预测）")
    print(f"{'':14}" + "  ".join(f"{s:>4}" for s in short))
    cf = metrics["confusion"]
    for i, intent in enumerate(INTENTS):
        row = f"{short[i]:<14}" + "  ".join(
            f"{cf[i][j]:>4}" for j in range(len(INTENTS))
        )
        print(row)

    # F1 含义解释
    print(f"""
【理解 Precision、Recall、F1】

以 after_sales（售后）为例，测试集里有若干条：
  Precision（精确率）= 模型预测为"售后"中，真正是售后的比例
                      → 模型说的准不准
  Recall（召回率）   = 所有真实"售后"中，被模型找出来的比例
                      → 模型有没有漏掉
  F1                 = Precision 和 Recall 的调和平均
                      → 两者的综合指标，任一很低都会拉低 F1

当类别不平衡时：
  一个只会说"purchase_order"的模型，Accuracy ≈ 17%（乱猜基准）
  但 macro F1 会很低，因为其他类 Recall=0
  所以用 macro F1 比 Accuracy 更公平。
""")

    # 与其他方法对比
    print(f"{'='*60}")
    print(f"  与其他方法对比")
    print(f"{'='*60}")
    print(f"\n  方法                    准确率    宏F1")
    print(f"  关键词规则（基线）       47.0%    0.464")
    print(f"  sentence-t + LR        76.1%    0.738")
    print(f"  BERT（本模型）          {metrics['accuracy']*100:.1f}%    {metrics['macro_f1']:.3f}")
    print(f"""
注意：
  - BERT 的优势在大数据集（>1000条）时更明显
  - 127 条数据 BERT 可能不比 sentence-t + LR 强
  - 这是正常的：数据量 >> 模型复杂度
  - 实际项目结论：先用 sentence-t + LR，收集更多数据再升级 BERT
""")

    # 错误分析
    errors = [(y_true[i], y_pred[i], texts[i])
              for i in range(len(y_true)) if y_true[i] != y_pred[i]]
    if errors:
        print(f"分类错误样本（共 {len(errors)} 条，展示前8）：")
        print(f"{'真实':<22} {'预测':<22} 文本")
        print("-" * 72)
        for true_id, pred_id, text in errors[:8]:
            print(f"{ID_TO_INTENT[true_id]:<22} {ID_TO_INTENT[pred_id]:<22} {text[:25]}")


# ── 主流程 ─────────────────────────────────────────────────────────────────────

def main():
    print("Step 5：评估 BERT 模型\n")

    if not os.path.exists(SAVE_DIR):
        print("错误：找不到 saved_model/，请先运行 step4_finetune.py")
        return
    if not os.path.exists(SPLIT_PATH):
        print("错误：找不到 data/split.json，请先运行 step3_dataset.py")
        return

    # 加载测试集
    with open(SPLIT_PATH, encoding="utf-8") as f:
        test_data = json.load(f)["test"]
    print(f"测试集：{len(test_data)} 条")

    # 加载模型
    print(f"加载模型：{SAVE_DIR}/")
    tokenizer = BertTokenizer.from_pretrained(SAVE_DIR)
    model     = BertForSequenceClassification.from_pretrained(SAVE_DIR)
    device    = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()

    # 预测
    dataset = IntentDataset(test_data, tokenizer, MAX_LENGTH)
    loader  = DataLoader(dataset, batch_size=BATCH_SIZE, shuffle=False)

    all_preds, all_labels = [], []
    with torch.no_grad():
        for batch in loader:
            logits = model(
                input_ids=batch["input_ids"].to(device),
                attention_mask=batch["attention_mask"].to(device),
            ).logits
            all_preds.extend(logits.argmax(dim=-1).cpu().tolist())
            all_labels.extend(batch["labels"].tolist())

    texts = [s["text"] for s in test_data]
    metrics = compute_metrics(all_labels, all_preds)
    print_report(metrics, all_labels, all_preds, texts)

    print("\n下一步：python step6_predict.py")
    print("  → 输入任意一句话，看模型给出的意图和概率分布")


if __name__ == "__main__":
    main()
