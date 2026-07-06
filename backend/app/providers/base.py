"""Абстракция провайдера LLM.

Контракт нарочно простой: провайдер принимает текст брифа и возвращает
СЫРОЙ текстовый ответ модели. Разбор JSON и валидация Pydantic живут в
сервисе decoder — так единый путь валидации покрывается тестами независимо
от того, какой провайдер используется.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class LLMProvider(Protocol):
    name: str

    async def generate(self, brief_text: str) -> str:
        """Вернуть сырой ответ модели (ожидается JSON-строка).

        Может бросить `ProviderFailure` при недоступности провайдера.
        """
        ...
