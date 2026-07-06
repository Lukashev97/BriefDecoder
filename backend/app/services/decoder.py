"""Сервис decode: оркестрация вызова провайдера, валидации и хранения.

Единый путь для всех провайдеров:
  provider.generate() -> сырой текст
  json.loads()        -> dict          (ошибка -> MalformedJSON)
  BriefResult.validate-> модель         (ошибка -> ValidationFailed:
                                         недостающие поля, неверный severity, ...)
Любой сбой сохраняется в run со статусом failed и безопасным кодом ошибки.
"""
from __future__ import annotations

import json
import uuid

from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from ..errors import (
    DecodeError,
    MalformedJSON,
    ProviderFailure,
    ValidationFailed,
)
from ..models import DecodeRun
from ..providers.base import LLMProvider
from ..schemas import BriefResult, RunStatus


async def decode_brief(
    *, text: str, provider: LLMProvider, session: AsyncSession
) -> DecodeRun:
    """Выполнить полный цикл decode и сохранить результат в БД."""
    run = DecodeRun(
        id=uuid.uuid4(),
        status=RunStatus.pending.value,
        input_text=text,
    )
    session.add(run)
    await session.flush()  # получаем строку в текущей транзакции

    raw_output: str | None = None
    try:
        raw_output = await provider.generate(text)
        run.raw_provider_output = raw_output

        result = _parse_and_validate(raw_output)

        run.result = result.model_dump(mode="json")
        run.status = RunStatus.succeeded.value
    except DecodeError as exc:
        # Ожидаемые доменные ошибки: сохраняем безопасный код/сообщение.
        run.status = RunStatus.failed.value
        run.error_code = exc.code
        run.error_message = exc.safe_message
        if raw_output is not None:
            run.raw_provider_output = raw_output
    except Exception:
        # Непредвиденное — не раскрываем деталей наружу.
        run.status = RunStatus.failed.value
        run.error_code = "internal_error"
        run.error_message = "Внутренняя ошибка при обработке брифа"

    await session.commit()
    await session.refresh(run)
    return run


def _parse_and_validate(raw_output: str) -> BriefResult:
    """Распарсить JSON и провалидировать по BriefResult.

    Выделено отдельно, чтобы напрямую покрывать тестами все режимы валидации.
    """
    try:
        data = json.loads(raw_output)
    except (json.JSONDecodeError, TypeError) as exc:
        raise MalformedJSON(detail=str(exc)) from exc

    try:
        return BriefResult.model_validate(data)
    except ValidationError as exc:
        raise ValidationFailed(detail=str(exc)) from exc


__all__ = ["decode_brief", "_parse_and_validate", "ProviderFailure"]
