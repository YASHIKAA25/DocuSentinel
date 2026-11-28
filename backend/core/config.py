from functools import lru_cache
from pathlib import Path

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
except ImportError:
    from pydantic import BaseModel

    class BaseSettings(BaseModel):  # type: ignore[no-redef]
        def __init__(self, **data):
            super().__init__(**data)

    def SettingsConfigDict(**kwargs):  # type: ignore[no-redef]
        return kwargs


class Settings(BaseSettings):
    app_name: str = "DocuSentinel API"
    environment: str = "development"
    demo_mode: bool = False
    local_mock: bool = True
    secret_key: str = "change-me-in-production"
    access_token_expire_minutes: int = 60
    database_url: str = "postgresql+psycopg2://docusentinel:local-dev-only@db:5432/docusentinel"
    redis_url: str = "redis://redis:6379/0"
    storage_root: Path = Path("./storage")
    object_storage_driver: str = "local"
    s3_endpoint_url: str | None = None
    s3_access_key_id: str | None = None
    s3_secret_access_key: str | None = None
    s3_bucket: str | None = None
    s3_region: str = "auto"
    ingestion_mode: str = "celery"
    max_upload_bytes: int = 25 * 1024 * 1024
    embedding_dimension: int = 1536
    retrieval_top_k: int = 8
    retrieval_min_score: float = 0.035
    groq_api_key: str | None = None
    openai_api_key: str | None = None
    genai_provider: str = "groq"
    llm_base_url: str = "https://api.groq.com/openai/v1"
    llm_model: str = "llama-3.3-70b-versatile"
    llm_timeout_seconds: float = 45.0
    llm_temperature: float = 0.1
    cors_origins: str = "http://localhost:3001,http://localhost:3000"
    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def genai_api_key(self) -> str | None:
        return self.groq_api_key if self.genai_provider.lower() == "groq" else self.openai_api_key

    @property
    def runtime_demo_mode(self) -> bool:
        return self.demo_mode or self.local_mock or not bool(self.genai_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    try:
        settings.storage_root.mkdir(parents=True, exist_ok=True)
    except OSError:
        pass
    return settings
