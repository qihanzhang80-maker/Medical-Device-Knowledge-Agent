from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import Literal


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # 数据库
    db_type: Literal["mysql", "sqlite"] = "sqlite"
    db_host: str = "localhost"
    db_port: int = 3306
    db_user: str = "root"
    db_password: str = ""
    db_name: str = "medical_device_kb"
    db_path: str = "./medical_device_kb.db"  # SQLite 文件路径

    # 企业微信
    wecom_token: str = ""
    wecom_encoding_aes_key: str = ""
    wecom_corp_id: str = ""
    wecom_agent_id: str = ""
    wecom_secret: str = ""

    # LLM
    llm_provider: Literal["openai", "anthropic", "qwen", "none"] = "none"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str = ""
    qwen_api_key: str = ""
    qwen_model: str = "qwen-plus"

    # 向量检索
    vector_store_type: Literal["faiss", "chroma"] = "faiss"
    vector_index_path: str = "./vector_index"

    # NLP 模型
    bert_model_path: str = ""
    embedding_model: str = "paraphrase-multilingual-MiniLM-L12-v2"
    embedding_cache_dir: str = "./models_cache"

    # 应用
    app_env: str = "development"
    log_level: str = "INFO"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    @property
    def database_url(self) -> str:
        if self.db_type == "sqlite":
            return f"sqlite+aiosqlite:///{self.db_path}"
        return (
            f"mysql+aiomysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
            f"?charset=utf8mb4"
        )

    @property
    def sync_database_url(self) -> str:
        if self.db_type == "sqlite":
            return f"sqlite:///{self.db_path}"
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
            f"?charset=utf8mb4"
        )


settings = Settings()
