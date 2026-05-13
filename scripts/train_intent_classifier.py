"""
Step 5: 用 sentence-transformers 编码 + LogisticRegression 训练意图分类器。

流程：
  1. 加载 data/training_corpus.csv
  2. 80/20 分层切分（与 evaluate_baseline.py 同种子，结果可对比）
  3. sentence-transformers 编码文本 → 384 维向量
  4. 训练 LogisticRegression（支持多分类，L2 正则）
  5. 测试集评估：Accuracy / F1 / 混淆矩阵
  6. 保存模型到 models/intent_classifier/

运行方式：
    python scripts/train_intent_classifier.py
"""
import csv
import os
import sys
import random
import pickle
from collections import defaultdict, Counter

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

random.seed(42)
np.random.seed(42)

INTENTS = [
    "purchase_order",
    "product_price_inquiry",
    "logistics_query",
    "qualification_bidding",
    "after_sales",
    "contact",
    "spam_ad",
    "usage_fault",
]

# ── 1. 加载 & 分层切分 ─────────────────────────────────────────────────────

def load_and_split(path: str, test_ratio: float = 0.2):
    with open(path, encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))

    by_intent: dict[str, list] = defaultdict(list)
    for r in rows:
        by_intent[r["intent"]].append(r)

    train, test = [], []
    for intent, items in by_intent.items():
        random.shuffle(items)
        cut = max(1, int(len(items) * test_ratio))
        test.extend(items[:cut])
        train.extend(items[cut:])

    return train, test


# ── 2. 编码 ────────────────────────────────────────────────────────────────

def encode(texts: list[str], model) -> np.ndarray:
    return model.encode(texts, normalize_embeddings=True, show_progress_bar=False)


# ── 3. 评估 ────────────────────────────────────────────────────────────────

def evaluate(y_true: list[str], y_pred: list[str], label: str = ""):
    if label:
        print(f"\n{'='*50}")
        print(f"  {label}")
        print(f"{'='*50}")

    tp = Counter()
    fp = Counter()
    fn = Counter()
    confusion: dict[str, Counter] = defaultdict(Counter)

    for true, pred in zip(y_true, y_pred):
        confusion[true][pred] += 1
        if pred == true:
            tp[true] += 1
        else:
            fp[pred] += 1
            fn[true] += 1

    print(f"\n{'意图':<25} {'P':>6} {'R':>6} {'F1':>6} {'支持':>5}")
    print("-" * 55)
    macro_f1 = 0.0
    for intent in INTENTS:
        p = tp[intent] / (tp[intent] + fp[intent]) if (tp[intent] + fp[intent]) > 0 else 0
        r = tp[intent] / (tp[intent] + fn[intent]) if (tp[intent] + fn[intent]) > 0 else 0
        f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0
        support = tp[intent] + fn[intent]
        macro_f1 += f1
        flag = "  ← 注意" if f1 < 0.5 else ""
        print(f"{intent:<25} {p:>6.3f} {r:>6.3f} {f1:>6.3f} {support:>5}{flag}")

    total = len(y_true)
    correct = sum(tp.values())
    macro = macro_f1 / len(INTENTS)
    print(f"\n整体准确率：{correct}/{total} = {correct/total*100:.1f}%")
    print(f"宏平均 F1 ：{macro:.3f}")

    # 混淆矩阵
    short = {i: i[:4] for i in INTENTS}
    print("\n混淆矩阵（行=真实，列=预测）")
    header = f"{'':14}" + "  ".join(f"{short[i]:>4}" for i in INTENTS)
    print(header)
    for true in INTENTS:
        row = f"{short[true]:<14}" + "  ".join(
            f"{confusion[true][pred]:>4}" for pred in INTENTS
        )
        print(row)

    return macro, correct / total


# ── 主流程 ─────────────────────────────────────────────────────────────────

def main():
    corpus_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "data", "training_corpus.csv",
    )
    model_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "models", "intent_classifier",
    )
    os.makedirs(model_dir, exist_ok=True)

    print("加载数据...")
    train_rows, test_rows = load_and_split(corpus_path, test_ratio=0.2)
    print(f"训练集：{len(train_rows)} 条  测试集：{len(test_rows)} 条")

    X_train_texts = [r["text"] for r in train_rows]
    y_train = [r["intent"] for r in train_rows]
    X_test_texts  = [r["text"] for r in test_rows]
    y_test  = [r["intent"] for r in test_rows]

    # 加载 sentence-transformers
    print("\n加载 sentence-transformers 模型...")
    from sentence_transformers import SentenceTransformer
    st_model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

    print("编码训练集...")
    X_train = encode(X_train_texts, st_model)
    print("编码测试集...")
    X_test  = encode(X_test_texts,  st_model)

    # 训练 LogisticRegression
    print("\n训练 LogisticRegression 分类器...")
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import LabelEncoder

    le = LabelEncoder()
    le.fit(INTENTS)
    y_train_enc = le.transform(y_train)

    clf = LogisticRegression(
        max_iter=1000,
        C=4.0,
        solver="lbfgs",
        random_state=42,
    )
    clf.fit(X_train, y_train_enc)

    # 预测
    y_pred_enc = clf.predict(X_test)
    y_pred = le.inverse_transform(y_pred_enc).tolist()

    # 评估
    macro_f1, acc = evaluate(y_test, y_pred, label="sentence-transformers + LogisticRegression")

    # 对比基线
    print("\n--- 与关键词基线对比 ---")
    print(f"关键词规则：准确率 47.0%，宏F1 0.464")
    print(f"语义+LR   ：准确率 {acc*100:.1f}%，宏F1 {macro_f1:.3f}")
    print(f"提升       ：准确率 +{acc*100-47.0:.1f}pp，宏F1 +{macro_f1-0.464:.3f}")

    # 典型错误
    errors = [(yt, yp, txt) for yt, yp, txt in zip(y_test, y_pred, X_test_texts) if yt != yp]
    if errors:
        print(f"\n--- 分类错误样本（共 {len(errors)} 条，展示前10）---")
        print(f"{'真实':<22} {'预测':<22} 文本")
        print("-" * 75)
        for true, pred, text in errors[:10]:
            print(f"{true:<22} {pred:<22} {text[:28]}")

    # 保存模型
    with open(os.path.join(model_dir, "classifier.pkl"), "wb") as f:
        pickle.dump({"clf": clf, "label_encoder": le}, f)
    print(f"\n模型已保存：{model_dir}/classifier.pkl")
    print("（推理时：encode(text) → clf.predict → le.inverse_transform）")


if __name__ == "__main__":
    main()
