"""Application configuration loaded securely from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]


def _resolve_env_file() -> str:
    root_env = PROJECT_ROOT / ".env"
    if root_env.exists():
        return str(root_env)
    backend_env = BACKEND_ROOT / ".env"
    if backend_env.exists():
        return str(backend_env)
    return str(root_env)


class Settings(BaseSettings):
    """Typed application configuration with safe defaults."""

    model_config = SettingsConfigDict(
        env_file=_resolve_env_file(),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "OpsMind AI"
    app_env: str = "development"
    log_level: str = "INFO"
    database_url: str = f"sqlite+aiosqlite:///{(BACKEND_ROOT / 'opsmind.db').as_posix()}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    rate_limit_requests_per_minute: int = 30
    max_upload_bytes: int = 1_048_576  # 1 MB
    serve_static_frontend: bool = False

    # Groq LLM settings
    groq_api_key: str = ""
    groq_primary_model: str = "openai/gpt-oss-120b"
    groq_fallback_model: str = "qwen/qwen3-32b"
    groq_timeout_seconds: float = 45.0
    groq_max_retries: int = 2

    # Hindsight Memory settings
    hindsight_api_url: str = "https://api.hindsight.ai"
    hindsight_api_key: str = ""
    hindsight_bank_id: str = "opsmind-incidents"
    hindsight_timeout_seconds: float = 30.0

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def is_groq_configured(self) -> bool:
        key = self.groq_api_key.strip()
        return bool(key) and key != "your_groq_api_key_here"

    def is_hindsight_configured(self) -> bool:
        url = self.hindsight_api_url.strip()
        if not url:
            return False
        # Cloud endpoints require an API key; self-hosted localhost instances may omit auth
        is_cloud = "hindsight.ai" in url or "vectorize.io" in url
        if is_cloud:
            key = self.hindsight_api_key.strip()
            return bool(key) and key != "your_hindsight_api_key_here"
        return True


@lru_cache
def get_settings() -> Settings:
    return Settings()
