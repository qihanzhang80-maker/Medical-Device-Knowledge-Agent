"""
数据库初始化脚本：同步创建所有表。
运行：python scripts/init_db.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import create_engine, text
from app.config import settings
from app.database import Base

# 导入所有 Model，确保 metadata 中注册了所有表
from app.models.product import Product  # noqa
from app.models.model_variant import ModelVariant  # noqa
from app.models.qualification import Qualification  # noqa
from app.models.faq import FAQ  # noqa
from app.models.conversation import Conversation  # noqa


def init_database() -> None:
    if settings.db_type == "sqlite":
        print(f"使用 SQLite：{settings.db_path}")
    else:
        print(f"连接数据库：{settings.db_host}:{settings.db_port}/{settings.db_name}")
        root_url = (
            f"mysql+pymysql://{settings.db_user}:{settings.db_password}"
            f"@{settings.db_host}:{settings.db_port}/?charset=utf8mb4"
        )
        root_engine = create_engine(root_url, echo=False)
        with root_engine.connect() as conn:
            conn.execute(text(
                f"CREATE DATABASE IF NOT EXISTS `{settings.db_name}` "
                f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            ))
            conn.commit()
        root_engine.dispose()
        print(f"数据库 `{settings.db_name}` 已就绪")

    engine = create_engine(settings.sync_database_url, echo=True)
    Base.metadata.create_all(engine)
    engine.dispose()
    print("OK: 所有表创建完成")


if __name__ == "__main__":
    init_database()
