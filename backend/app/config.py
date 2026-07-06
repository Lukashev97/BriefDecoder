"""Настройки приложения, читаются из переменных окружения / .env."""
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Подключение к БД. По умолчанию — локальный Postgres из docker-compose.
    database_url: str = (
        "postgresql+asyncpg://brief:brief@localhost:5432/brief_decoder"
    )

    # Какой провайдер LLM использовать: fake (без ключей) или pydantic_ai (реальный).
    llm_provider: Literal["fake", "pydantic_ai"] = "fake"

    # Настройки реального провайдера (нужны только при llm_provider=pydantic_ai).
    # Формат модели PydanticAI, например "anthropic:claude-sonnet-5"
    # или "openai:gpt-4o-mini".
    llm_model: str = "anthropic:claude-sonnet-5"
    anthropic_api_key: str | None = None
    openai_api_key: str | None = None

    # CORS: источники, которым разрешён доступ (расширение обращается напрямую).
    cors_allow_origins: list[str] = ["*"]

    # Создавать таблицы при старте (удобно для локального прогона без миграций).
    auto_create_tables: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
