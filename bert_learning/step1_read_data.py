"""
Step 1：从 Excel 读取意图样本数据，保存为 CSV。

学习要点：
- 了解数据的格式和分布
- 理解"标签"在分类任务中的作用（文本 → 整数 ID）
- 观察类别不平衡问题

运行：python step1_read_data.py
"""

import os
import csv
from collections import Counter
import openpyxl

# ── 配置 ──────────────────────────────────────────────────────────────────────

XLSX_PATH = os.path.join(os.path.dirname(__file__), "..", "意图标签体系_丹美医疗.xlsx")

# 意图名称 → 标签 ID（整数）的映射
# BERT 分类层输出的是 logits[0..7]，需要一个固定的 ID→名称 对应表
INTENT_TO_ID = {
    "purchase_order":        0,
    "product_price_inquiry": 1,
    "logistics_query":       2,
    "qualification_bidding": 3,
    "after_sales":           4,
    "contact":               5,
    "spam_ad":               6,
    "usage_fault":           7,
}
ID_TO_INTENT = {v: k for k, v in INTENT_TO_ID.items()}

# Excel 中的 sheet 名 → 意图 code 映射
SHEET_TO_CODE = {
    "购买与订单":   "purchase_order",
    "产品价格咨询": "product_price_inquiry",
    "物流与配送":   "logistics_query",
    "招标与资质":   "qualification_bidding",
    "售后与服务":   "after_sales",
    "联系电话":     "contact",
    "广告":         "spam_ad",
    "使用与故障":   "usage_fault",
}

OUTPUT_CSV = os.path.join(os.path.dirname(__file__), "data", "corpus.csv")


def read_samples_from_xlsx(xlsx_path: str) -> list[dict]:
    """
    从每个意图 sheet 中提取样本问题。

    每个 sheet 的结构：
    - 第 1 行：标题
    - 第 2~6 行：元信息（定义、关键词等）
    - 第 8 行："▼ 典型问法样本..."
    - 第 9 行：表头（序号 | 客户问法 | 难度 | 标注说明）
    - 第 10 行起：样本数据
    """
    wb = openpyxl.load_workbook(xlsx_path)
    samples = []

    for sheet_name, intent_code in SHEET_TO_CODE.items():
        if sheet_name not in wb.sheetnames:
            print(f"  [警告] 找不到 sheet：{sheet_name}")
            continue

        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))

        # 找到"客户问法"表头所在行
        header_row_idx = None
        for i, row in enumerate(rows):
            if row[1] == "客户问法":
                header_row_idx = i
                break

        if header_row_idx is None:
            print(f"  [警告] {sheet_name} 未找到表头")
            continue

        # 表头下一行开始是样本
        for row in rows[header_row_idx + 1:]:
            text = row[1]  # B 列：客户问法
            diff = row[2]  # C 列：难度

            # 跳过空行或非样本行（难度图例行等）
            if not text or not isinstance(text, str):
                continue
            if diff not in ("简单", "中等", "困难"):
                continue

            samples.append({
                "text":       text.strip(),
                "intent":     intent_code,
                "label":      INTENT_TO_ID[intent_code],
                "difficulty": diff,
            })

    return samples


def analyze_samples(samples: list[dict]):
    """打印数据分布分析。"""
    print(f"\n{'='*50}")
    print(f"  数据集概况")
    print(f"{'='*50}")
    print(f"总样本数：{len(samples)} 条\n")

    counter = Counter(s["intent"] for s in samples)
    diff_counter = Counter(s["difficulty"] for s in samples)

    print(f"{'意图':<25} {'数量':>4}  {'标签ID':>5}  分布")
    print("-" * 55)
    for intent, cnt in sorted(counter.items(), key=lambda x: -x[1]):
        bar = "█" * cnt
        label_id = INTENT_TO_ID[intent]
        print(f"{intent:<25} {cnt:>4}  [{label_id}]      {bar}")

    print(f"\n难度分布：")
    for diff in ["简单", "中等", "困难"]:
        cnt = diff_counter.get(diff, 0)
        print(f"  {diff}：{cnt} 条 ({cnt/len(samples)*100:.0f}%)")

    print("\n⚠ 注意：最多类(purchase_order=22) vs 最少类(spam_ad=5)")
    print("  这叫「类别不平衡」，BERT 训练时需要注意。")

    # 展示几条样本
    print(f"\n示例数据（前5条）：")
    print(f"{'文本':<28} {'意图':<25} {'标签'}")
    print("-" * 65)
    for s in samples[:5]:
        print(f"{s['text']:<28} {s['intent']:<25} {s['label']}")


def save_csv(samples: list[dict], output_path: str):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=["text", "intent", "label", "difficulty"])
        writer.writeheader()
        writer.writerows(samples)
    print(f"\n✓ 数据已保存：{output_path}")


if __name__ == "__main__":
    print("Step 1：读取 Excel 数据\n")
    print(f"数据源：{XLSX_PATH}")

    samples = read_samples_from_xlsx(XLSX_PATH)
    analyze_samples(samples)
    save_csv(samples, OUTPUT_CSV)

    print("\n" + "="*50)
    print("下一步：python step2_tokenizer.py")
    print("  → 了解 BERT 如何把中文句子转成数字")
