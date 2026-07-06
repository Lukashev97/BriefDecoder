"""Pydantic-схемы: контракт API и структурированный вывод LLM.

`BriefResult` — центральная модель, через которую валидируется ответ LLM.
Именно её `model_validate` ловит: недостающие поля, неверный `severity`,
лишние типы и т.п.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


class Severity(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class RunStatus(str, Enum):
    pending = "pending"
    succeeded = "succeeded"
    failed = "failed"


class Risk(BaseModel):
    """Один риск в структурированном результате."""

    model_config = {"extra": "forbid"}

    risk: str = Field(..., min_length=1)
    severity: Severity
    reason: str = Field(..., min_length=1)


class BriefResult(BaseModel):
    """Структурированный результат разбора брифа.

    Это та схема, которую обязан вернуть LLM. Валидация выполняется через
    `BriefResult.model_validate(...)` в сервисе decoder.
    """

    model_config = {"extra": "forbid"}

    summary: str = Field(..., min_length=1)
    goals: list[str] = Field(default_factory=list)
    deliverables: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    risks: list[Risk] = Field(default_factory=list)
    clarifying_questions: list[str] = Field(default_factory=list)
    recommended_next_action: str = Field(..., min_length=1)

    @field_validator("goals", "deliverables", "constraints", "clarifying_questions")
    @classmethod
    def _strip_empty_items(cls, values: list[str]) -> list[str]:
        # Отбрасываем пустые строки, которые иногда возвращает модель.
        return [v.strip() for v in values if v and v.strip()]


# --- Контракт HTTP API ---------------------------------------------------


class DecodeRequest(BaseModel):
    """Тело запроса POST /v1/briefs/decode."""

    text: str = Field(..., min_length=1, max_length=20_000, description="Сырой текст брифа")

    @field_validator("text")
    @classmethod
    def _not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Текст брифа не может быть пустым")
        return v


class SafeError(BaseModel):
    """Безопасное для клиента представление ошибки (без внутренних деталей)."""

    code: str
    message: str


class RunResponse(BaseModel):
    """Ответ по одному run — и для decode, и для получения по id."""

    id: UUID
    status: RunStatus
    input_text: str
    result: Optional[BriefResult] = None
    error: Optional[SafeError] = None
    created_at: datetime
    updated_at: datetime
