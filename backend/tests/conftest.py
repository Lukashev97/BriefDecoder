"""Общие фикстуры тестов.

Тесты гоняются на in-memory SQLite (через GUID/JSON-совместимые типы),
чтобы не требовать поднятого Postgres. Провайдер по умолчанию — fake.
"""
from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db import Base, get_session
from app.main import create_app
from app.providers.fake import FakeProvider
from app.routers.briefs import get_provider


@pytest_asyncio.fixture
async def sessionmaker_fixture():
    # Единый in-memory SQLite на всё соединение (StaticPool).
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    maker = async_sessionmaker(engine, expire_on_commit=False)
    yield maker
    await engine.dispose()


@pytest_asyncio.fixture
async def make_client(sessionmaker_fixture):
    """Фабрика клиента: позволяет задать режим fake-провайдера на тест."""

    def _make(provider: FakeProvider | None = None) -> AsyncClient:
        app = create_app()

        async def _override_session() -> AsyncIterator:
            async with sessionmaker_fixture() as session:
                yield session

        app.dependency_overrides[get_session] = _override_session
        app.dependency_overrides[get_provider] = lambda: provider or FakeProvider()
        return AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        )

    return _make


@pytest.fixture
def sample_brief() -> str:
    return (
        "We need a landing page for a B2B SaaS analytics product. "
        "The page should explain the product, include pricing teaser, "
        "capture emails, and be ready in 2 weeks. Budget is limited. "
        "We also need copy suggestions and basic SEO."
    )
