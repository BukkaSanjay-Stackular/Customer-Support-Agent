from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables.

    Do not hardcode secrets or paths. Configure via `.env`.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_env: str = Field(default="dev", alias="APP_ENV")

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # CORS
    cors_allow_origins: str = Field(
        default="http://localhost:8501,http://127.0.0.1:8501",
        alias="CORS_ALLOW_ORIGINS",
    )

    # LLM provider
    llm_provider: str = Field(default="auto", alias="LLM_PROVIDER")

    # LangSmith tracing
    langsmith_tracing: str = Field(default="false", alias="LANGSMITH_TRACING")
    langsmith_endpoint: str = Field(default="https://api.smith.langchain.com", alias="LANGSMITH_ENDPOINT")
    langsmith_api_key: str = Field(default="", alias="LANGSMITH_API_KEY")
    langsmith_project: str = Field(default="CustomerSupportAgent", alias="LANGSMITH_PROJECT")

    # Gemini
    google_api_key: str = Field(default="", alias="GOOGLE_API_KEY")
    gemini_model: str = Field(default="gemini-1.5-flash", alias="GEMINI_MODEL")

    # Ollama (local)
    ollama_base_url: str = Field(default="http://127.0.0.1:11434", alias="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="", alias="OLLAMA_MODEL")

    confidence_escalation_threshold: float = Field(default=0.6, alias="CONFIDENCE_ESCALATION_THRESHOLD")

    data_dir: str = Field(default="./data", alias="DATA_DIR")
    excel_workbook_path: str = Field(default="./data/mock_support_data.xlsx", alias="EXCEL_WORKBOOK_PATH")
    sqlite_path: str = Field(default="./data/support.db", alias="SQLITE_PATH")

    docs_dir: str = Field(default="./data/docs", alias="DOCS_DIR")
    faiss_dir: str = Field(default="./data/faiss", alias="FAISS_DIR")

    embedding_model_name: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        alias="EMBEDDING_MODEL_NAME",
    )

    rag_top_k: int = Field(default=4, alias="RAG_TOP_K")

    # Mock data sizing (Excel)
    mock_orders_count: int = Field(default=200, alias="MOCK_ORDERS_COUNT")
    mock_refunds_count: int = Field(default=120, alias="MOCK_REFUNDS_COUNT")
    mock_users_count: int = Field(default=250, alias="MOCK_USERS_COUNT")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
