"""
精简版意图识别 - 训练

流程：
  CSV数据 → TF-IDF 变向量 → SVM 学规律 → 保存模型

不需要下载任何模型，只用 scikit-learn。
运行：python step1_train.py
"""
import csv
import pickle
import os
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

# ── 1. 读数据 ──────────────────────────────────────────────

DATA_PATH  = os.path.join(os.path.dirname(__file__), "../data/training_corpus.csv")
MODEL_PATH = os.path.join(os.path.dirname(__file__), "model/intent_model.pkl")

texts, labels = [], []
with open(DATA_PATH, encoding="utf-8-sig") as f:
    for row in csv.DictReader(f):
        texts.append(row["text"])
        labels.append(row["intent"])

print(f"加载数据：{len(texts)} 条")
print(f"类别分布：{dict(Counter(labels))}\n")

# ── 2. 切分训练集/测试集 ───────────────────────────────────

X_train, X_test, y_train, y_test = train_test_split(
    texts, labels, test_size=0.2, random_state=42, stratify=labels
)
print(f"训练集：{len(X_train)} 条  测试集：{len(X_test)} 条")

# ── 3. 训练 ────────────────────────────────────────────────
#
# Pipeline 把两步合成一个对象：
#   TfidfVectorizer：文字 → 数字向量
#     analyzer='char'：按字切分（中文没有空格，按字比按词更稳）
#     ngram_range=(1,2)：单字 + 双字组合，捕获"下单""注册证"等词
#
#   LinearSVC：线性支持向量机，小数据集上常比 LR 更准

model = Pipeline([
    ("tfidf", TfidfVectorizer(analyzer="char", ngram_range=(1, 2))),
    ("clf",   LinearSVC(max_iter=2000, C=1.0)),
])

print("\n训练中...", end=" ")
model.fit(X_train, y_train)
print("完成（不到1秒）")

# ── 4. 评估 ────────────────────────────────────────────────

y_pred = model.predict(X_test)
acc = accuracy_score(y_test, y_pred)

print(f"\n准确率：{acc*100:.1f}%")
print("\n各类详细指标：")
print(classification_report(y_test, y_pred, zero_division=0))

# ── 5. 保存模型 ────────────────────────────────────────────

os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
with open(MODEL_PATH, "wb") as f:
    pickle.dump(model, f)

print(f"模型已保存：{MODEL_PATH}")
print("\n下一步：python step2_predict.py")
