"""Провайдеры LLM и их фабрика."""
from __future__ import annotations

from ..config import Settings
from .base import LLMProvider
from .fake import FakeProvider


def build_provider(settings: Settings) -> LLMProvider:
    """Собрать провайдер по настройкам.

    fake — детерминированный мок без ключей;
    pydantic_ai — реальный вызов через PydanticAI.
    """
    if settings.llm_provider == "pydantic_ai":
        # Импортируем лениво, чтобы fake-режим не тянул тяжёлые зависимости.
        from .pydantic_ai_provider import PydanticAIProvider

        return PydanticAIProvider(settings)
    return FakeProvider()


__all__ = ["LLMProvider", "FakeProvider", "build_provider"]
