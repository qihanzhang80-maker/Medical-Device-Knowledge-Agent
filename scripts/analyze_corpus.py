import csv
from collections import Counter

with open("data/training_corpus.csv", encoding="utf-8-sig") as f:
    rows = list(csv.DictReader(f))

total = len(rows)
counter = Counter(r["intent"] for r in rows)
seed_c = Counter(r["intent"] for r in rows if r["source"] == "seed")
gen_c  = Counter(r["intent"] for r in rows if r["source"] == "generated")

lens = [len(r["text"]) for r in rows]
print(f"总样本：{total} 条")
print(f"平均长度：{sum(lens)/len(lens):.1f} 字  最短：{min(lens)} 字  最长：{max(lens)} 字\n")

print(f"{'意图':<25} {'种子':>5} {'生成':>6} {'合计':>6} {'占比':>7}  分布")
print("-" * 70)
for intent, cnt in sorted(counter.items(), key=lambda x: -x[1]):
    bar = "█" * int(cnt / total * 25)
    print(f"{intent:<25} {seed_c[intent]:>5} {gen_c[intent]:>6} {cnt:>6}  {cnt/total*100:>5.1f}%  {bar}")

print("\n--- 文本长度分布 ---")
buckets = [
    (1,  10,  "极短(1-10字)"),
    (11, 20,  "短(11-20字)"),
    (21, 40,  "中(21-40字)"),
    (41, 999, "长(41+字)"),
]
for lo, hi, label in buckets:
    cnt = sum(1 for r in rows if lo <= len(r["text"]) <= hi)
    print(f"{label:<15} {cnt:>4} 条  {cnt/total*100:.1f}%")
