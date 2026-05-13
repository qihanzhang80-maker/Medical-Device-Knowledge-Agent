from docx import Document
import os

path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "知识库.docx")
out = os.path.join(os.path.dirname(__file__), "docx_content.txt")
doc = Document(path)

with open(out, "w", encoding="utf-8") as f:
    f.write(f"段落数: {len(doc.paragraphs)}, 表格数: {len(doc.tables)}\n")
    f.write("=== 段落内容 ===\n")
    for i, p in enumerate(doc.paragraphs):
        if p.text.strip():
            f.write(f"[{i}] [{p.style.name}] {p.text[:200]}\n")
    f.write("=== 表格 ===\n")
    for t, table in enumerate(doc.tables):
        f.write(f"-- Table {t}: {len(table.rows)}行 x {len(table.columns)}列 --\n")
        for row in table.rows[:15]:
            cells = [c.text.strip()[:50] for c in row.cells]
            f.write(" | ".join(cells) + "\n")
        if len(table.rows) > 15:
            f.write(f"  ... 共{len(table.rows)}行\n")

print("done")
