"""
向量索引构建脚本（同步版本，用于一次性初始化）。
运行：python scripts/build_index.py
"""
import sys
import os
import asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.config import settings
from app.services.index_service import index_service


async def main() -> None:
    print("开始构建向量索引...")
    print(f"嵌入模型：{settings.embedding_model}")
    print(f"索引路径：{settings.vector_index_path}")

    engine = create_async_engine(settings.database_url, echo=False)
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with async_session() as db:
        count = await index_service.rebuild(db)

    await engine.dispose()

    if count > 0:
        print(f"\n✓ 向量索引构建完成，共 {count} 条文档")
        print("  现在可以启动服务：uvicorn app.main:app --reload --port 8000")
    else:
        print("\n✗ 知识库为空，请先运行：python scripts/seed_data.py")


if __name__ == "__main__":
    asyncio.run(main())
