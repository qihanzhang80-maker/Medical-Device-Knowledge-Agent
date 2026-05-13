"""
为 products 和 faqs 表添加 MySQL FULLTEXT 索引。
提升产品名称、描述、使用场景的全文检索性能与召回率。
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from sqlalchemy import create_engine, text
from app.config import settings

DSN = (
    f"mysql+pymysql://{settings.db_user}:{settings.db_password}"
    f"@{settings.db_host}:{settings.db_port}/{settings.db_name}"
    f"?charset=utf8mb4"
)

INDEXES = [
    # products 表：对名称、描述、使用场景建立全文索引
    ("products", "ft_products_search",
     "ALTER TABLE products ADD FULLTEXT INDEX ft_products_search "
     "(name, standard_name, description, scenarios)"),
    # faqs 表：对问题和答案建立全文索引
    ("faqs", "ft_faqs_search",
     "ALTER TABLE faqs ADD FULLTEXT INDEX ft_faqs_search (question, answer)"),
]


def index_exists(conn, table: str, index_name: str) -> bool:
    result = conn.execute(text(
        "SELECT COUNT(*) FROM information_schema.statistics "
        "WHERE table_schema = :db AND table_name = :tbl AND index_name = :idx"
    ), {"db": settings.db_name, "tbl": table, "idx": index_name})
    return result.scalar() > 0


def run():
    engine = create_engine(DSN)
    with engine.connect() as conn:
        for table, idx_name, ddl in INDEXES:
            if index_exists(conn, table, idx_name):
                print(f"  已存在：{idx_name}，跳过")
                continue
            print(f"  创建索引：{idx_name} ...")
            conn.execute(text(ddl))
            conn.commit()
            print(f"  ✓ {idx_name} 创建成功")
    print("\nFULLTEXT 索引添加完成")


if __name__ == "__main__":
    run()
