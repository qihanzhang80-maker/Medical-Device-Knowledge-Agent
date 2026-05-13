"""
示例数据导入脚本。
运行：python scripts/seed_data.py
会将 data/ 目录下的 JSON 文件导入到 MySQL 数据库中。
"""
import sys
import os
import json
from datetime import date
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.config import settings
from app.database import Base
from app.models.product import Product
from app.models.model_variant import ModelVariant
from app.models.qualification import Qualification
from app.models.faq import FAQ

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def load_json(filename: str) -> list:
    path = os.path.join(DATA_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def seed_products(session: Session) -> dict[str, int]:
    """导入产品、型号、资质数据，返回产品名称→ID 映射。"""
    products_data = load_json("sample_products.json")
    name_to_id: dict[str, int] = {}

    for p_data in products_data:
        # 检查是否已存在（幂等）
        existing = session.query(Product).filter_by(name=p_data["name"]).first()
        if existing:
            print(f"  产品已存在，跳过：{p_data['name']}")
            name_to_id[p_data["name"]] = existing.product_id
            continue

        product = Product(
            name=p_data["name"],
            standard_name=p_data["standard_name"],
            category=p_data["category"],
            brand=p_data.get("brand"),
            department=p_data.get("department"),
            description=p_data.get("description"),
            scenarios=p_data.get("scenarios"),
            status=p_data.get("status", "active"),
        )
        session.add(product)
        session.flush()
        print(f"  OK 新增产品：{product.name}（ID={product.product_id}）")
        name_to_id[product.name] = product.product_id

        # 型号
        for v_data in p_data.get("variants", []):
            variant = ModelVariant(
                product_id=product.product_id,
                model_name=v_data["model_name"],
                specs=v_data.get("specs"),
                material=v_data.get("material"),
                packaging=v_data.get("packaging"),
                price_range=v_data.get("price_range", "面议"),
                stock_status=v_data.get("stock_status", "in_stock"),
            )
            session.add(variant)
            print(f"    → 型号：{variant.model_name}")

        # 资质
        q_data = p_data.get("qualification")
        if q_data:
            expiry = None
            if q_data.get("expiry_date"):
                expiry = date.fromisoformat(q_data["expiry_date"])
            qual = Qualification(
                product_id=product.product_id,
                registration_number=q_data.get("registration_number"),
                production_license=q_data.get("production_license"),
                company_qual=q_data.get("company_qual"),
                expiry_date=expiry,
                certification_info=q_data.get("certification_info"),
            )
            session.add(qual)

    session.commit()
    return name_to_id


def seed_faqs(session: Session, name_to_id: dict[str, int]) -> None:
    """导入 FAQ 数据。"""
    faqs_data = load_json("sample_faqs.json")

    for f_data in faqs_data:
        existing = session.query(FAQ).filter_by(question=f_data["question"]).first()
        if existing:
            print(f"  FAQ已存在，跳过：{f_data['question'][:30]}...")
            continue

        faq = FAQ(
            question=f_data["question"],
            standard_question=f_data.get("standard_question"),
            answer=f_data["answer"],
            related_products=f_data.get("related_products", []),
            tags=f_data.get("tags", []),
        )
        session.add(faq)
        print(f"  OK 新增FAQ：{faq.question[:40]}")

    session.commit()


def main() -> None:
    print("开始导入示例数据...")
    engine = create_engine(settings.sync_database_url, echo=False)
    with Session(engine) as session:
        print("\n[1/2] 导入产品、型号、资质...")
        name_to_id = seed_products(session)

        print("\n[2/2] 导入 FAQ...")
        seed_faqs(session, name_to_id)

    engine.dispose()
    print("\nOK 示例数据导入完成！")
    print("  接下来运行：python scripts/build_index.py  构建向量索引")


if __name__ == "__main__":
    main()
