"""Тесты fake-провайдера и его сбойных режимов."""
from __future__ import annotations

import json

import pytest

from app.errors import ProviderFailure
from app.providers.fake import FakeProvider
from app.schemas import BriefResult


async def test_fake_valid_output_matches_schema(sample_brief):
    raw = await FakeProvider().generate(sample_brief)
    result = BriefResult.model_validate(json.loads(raw))
    assert result.goals
    assert result.risks


async def test_fake_is_deterministic(sample_brief):
    a = await FakeProvider().generate(sample_brief)
    b = await FakeProvider().generate(sample_brief)
    assert a == b


async def test_fake_detects_short_deadline(sample_brief):
    raw = await FakeProvider().generate(sample_brief)
    data = json.loads(raw)
    # В брифе «2 weeks» -> должен появиться риск с severity=high.
    assert any(r["severity"] == "high" for r in data["risks"])


async def test_fake_raise_mode():
    with pytest.raises(ProviderFailure):
        await FakeProvider(mode="raise").generate("что угодно")


async def test_fake_malformed_json_mode():
    raw = await FakeProvider(mode="malformed_json").generate("x")
    with pytest.raises(json.JSONDecodeError):
        json.loads(raw)
