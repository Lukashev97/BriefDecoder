"""Реальный провайдер на PydanticAI.

Использует PydanticAI Agent со структурированным `output_type=BriefResult`:
модель обязана вернуть данные под схему, PydanticAI сам делает retry при
несоответствии. Наружу отдаём сырой JSON провалидированного результата —
сервис decoder затем ещё раз валидирует его тем же путём, что и fake-провайдер
(единый код валидации).
"""
from __future__ import annotations

import os

from ..config import Settings
from ..errors import ProviderFailure
from ..schemas import BriefResult

SYSTEM_PROMPT = (
    "Ты ассистент, который разбирает клиентские брифы и задачи. "
    "На основе текста верни структурированный разбор: краткое резюме, цели, "
    "ожидаемые артефакты (deliverables), ограничения, риски с оценкой severity "
    "(low|medium|high) и причиной, уточняющие вопросы и рекомендованное "
    "следующее действие. Отвечай строго по заданной схеме."
)


class PydanticAIProvider:
    name = "pydantic_ai"

    def __init__(self, settings: Settings):
        # PydanticAI берёт ключи из окружения — прокинем из настроек, если заданы.
        if settings.anthropic_api_key:
            os.environ.setdefault("ANTHROPIC_API_KEY", settings.anthropic_api_key)
        if settings.openai_api_key:
            os.environ.setdefault("OPENAI_API_KEY", settings.openai_api_key)

        # Импорт внутри конструктора — тяжёлая зависимость не грузится в fake-режиме.
        from pydantic_ai import Agent

        self._agent = Agent(
            settings.llm_model,
            output_type=BriefResult,
            system_prompt=SYSTEM_PROMPT,
        )

    async def generate(self, brief_text: str) -> str:
        try:
            result = await self._agent.run(brief_text)
        except Exception as exc:  # сеть, авторизация, исчерпанные retry и т.п.
            raise ProviderFailure(detail=f"{type(exc).__name__}: {exc}") from exc

        # Возвращаем JSON провалидированного результата как «сырой» вывод.
        return result.output.model_dump_json()
