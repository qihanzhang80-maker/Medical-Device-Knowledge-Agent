import logging
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from app.config import settings
from app.database import init_db
from app.knowledge.vector_store import vector_store
from app.routers import chat, wecom, knowledge_base, logs

logging.basicConfig(
    level=getattr(logging, settings.log_level.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # ── 启动 ──────────────────────────────────
    logger.info("初始化数据库表...")
    await init_db()

    logger.info("加载向量索引...")
    loaded = vector_store.load()
    if not loaded:
        logger.warning(
            "向量索引未找到，请运行 `python scripts/build_index.py` 或调用 POST /api/kb/rebuild-index"
        )

    logger.info("服务启动完成，环境：%s", settings.app_env)
    yield

    # ── 关闭 ──────────────────────────────────
    from app.wecom.message_sender import message_sender
    await message_sender.close()
    logger.info("服务已关闭")


app = FastAPI(
    title="医疗器械知识库智能问答系统",
    description="基于 RAG + 企业微信的医疗器械产品咨询与经销商支持平台",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)
app.include_router(wecom.router)
app.include_router(knowledge_base.router)
app.include_router(logs.router)


@app.get("/", include_in_schema=False)
async def chat_ui():
    return FileResponse(os.path.join(os.path.dirname(__file__), "static", "index.html"))


@app.get("/health", tags=["系统"])
async def health_check() -> dict:
    return {
        "status": "ok",
        "env": settings.app_env,
        "vector_index_ready": vector_store.is_ready(),
        "llm_provider": settings.llm_provider,
    }
