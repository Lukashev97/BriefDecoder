"""Доменные ошибки и коды безопасных ошибок.

Внутренние детали (стектрейсы, сырые ответы) наружу не отдаём — клиент
получает только стабильный `code` и человекочитаемое `message`.
"""
from __future__ import annotations


class ErrorCode:
    PROVIDER_FAILURE = "provider_failure"
    MALFORMED_JSON = "malformed_json"
    VALIDATION_FAILED = "validation_failed"
    INTERNAL = "internal_error"


class DecodeError(Exception):
    """Базовая ошибка процесса decode с безопасным кодом и сообщением."""

    code: str = ErrorCode.INTERNAL
    safe_message: str = "Внутренняя ошибка"

    def __init__(self, safe_message: str | None = None, *, detail: str | None = None):
        self.safe_message = safe_message or self.safe_message
        # detail — только для логов, наружу не отдаём.
        self.detail = detail
        super().__init__(detail or self.safe_message)


class ProviderFailure(DecodeError):
    code = ErrorCode.PROVIDER_FAILURE
    safe_message = "Провайдер LLM недоступен или вернул ошибку"


class MalformedJSON(DecodeError):
    code = ErrorCode.MALFORMED_JSON
    safe_message = "LLM вернул некорректный JSON"


class ValidationFailed(DecodeError):
    code = ErrorCode.VALIDATION_FAILED
    safe_message = "Структура ответа LLM не прошла валидацию"
