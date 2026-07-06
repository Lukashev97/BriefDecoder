"""ORM-модель прогона decode.

Хранит все обязательные по ТЗ поля: id, статус, входной текст,
структурированный результат, сырой вывод провайдера, безопасную ошибку
и таймстемпы.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import JSON, TypeDecorator, CHAR
from sqlalchemy.dialects.postgresql import UUID as PGUUID

from .db import Base


class GUID(TypeDecorator):
    """UUID, работающий и на Postgres (native), и на SQLite (CHAR).

    Нужен, чтобы тесты гоняли на SQLite, а прод — на Postgres.
    """

    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(PGUUID(as_uuid=True))
        return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        if dialect.name == "postgresql":
            return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        return value if isinstance(value, uuid.UUID) else uuid.UUID(str(value))


class DecodeRun(Base):
    __tablename__ = "decode_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID(), primary_key=True, default=uuid.uuid4
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    input_text: Mapped[str] = mapped_column(Text, nullable=False)

    # Провалидированный структурированный результат (dict) либо None при ошибке.
    result: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # Сырой ответ провайдера как есть (для отладки/аудита).
    raw_provider_output: Mapped[str | None] = mapped_column(Text, nullable=True)

    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
