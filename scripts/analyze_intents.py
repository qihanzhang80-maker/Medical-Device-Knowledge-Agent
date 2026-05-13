import openpyxl

wb = openpyxl.load_workbook("客户常见问题.xlsx")
ws = wb["提取表格"]

rows = list(ws.iter_rows(min_row=1, max_row=ws.max_row, values_only=True))

# 找到 header 行（包含"日期"的那行）
header_row = None
for i, row in enumerate(rows):
    if row[0] == "日期":
        header_row = i
        break

header = rows[header_row]
cols = [header[i] for i in range(1, 9)]  # 跳过"日期"列

totals = {c: 0 for c in cols if c}
for row in rows[header_row + 1:]:
    if row[0] is None or "合计" in str(row[0]):
        continue
    for i, c in enumerate(cols, 1):
        v = row[i]
        if c and v and isinstance(v, (int, float)):
            totals[c] += int(v)

grand = sum(totals.values())
print(f"真实客户消息总量: {grand} 条（16天，4.18~5.8）\n")
print(f"{'意图分类':<14} {'消息数':>6} {'占比':>7}  分布")
print("-" * 55)
for k, v in sorted(totals.items(), key=lambda x: -x[1]):
    bar = "█" * int(v / grand * 30)
    print(f"{k:<14} {v:>6}  {v/grand*100:>5.1f}%  {bar}")

print("\n--- 关键发现 ---")
top = sorted(totals.items(), key=lambda x: -x[1])
print(f"TOP1: {top[0][0]} ({top[0][1]}条, {top[0][1]/grand*100:.1f}%)")
print(f"TOP2: {top[1][0]} ({top[1][1]}条, {top[1][1]/grand*100:.1f}%)")
print(f"TOP3: {top[2][0]} ({top[2][1]}条, {top[2][1]/grand*100:.1f}%)")
missing = [k for k, v in totals.items() if v == 0]
if missing:
    print(f"零数据类别: {missing}")
