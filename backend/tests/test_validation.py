"""Юнит-тесты валидации структурированного вывода (без HTTP и БД)."""
from __future__ import annotations

import json

import pytest

from app.errors import MalformedJSON, ValidationFailed
from app.schemas import BriefResult, Risk, Severity
from app.services.decoder import _parse_and_validate


def _valid_payload() -> dict:
    return {
        "summary": "Клиенту нужен лендинг для B2B SaaS",
        "goals": ["Запустить лендинг"],
        "deliverables": ["Тексты", "SEO"],
        "constraints": ["Срок 2 недели", "Ограниченный бюджет"],
        "risks": [
            {"risk": "Сжатые сроки", "severity": "high", "reason": "2 недели на всё"}
        ],
        "clarifying_questions": ["Какой бюджет?"],
        "recommended_next_action": "Согласовать объём и подготовить смету",
    }


def test_valid_structured_output_parses():
    result = _parse_and_validate(json.dumps(_valid_payload()))
    assert isinstance(result, BriefResult)
    assert result.risks[0].severity is Severity.high
    assert result.summary.startswith("Клиенту")


def test_malformed_json_raises():
    with pytest.raises(MalformedJSON):
        _parse_and_validate('{"summary": "oops", "goals": [')


def test_missing_required_field_raises():
    payload = _valid_payload()
    payload.pop("recommended_next_action")
    with pytest.raises(ValidationFailed):
        _parse_and_validate(json.dumps(payload))


def test_invalid_severity_raises():
    payload = _valid_payload()
    payload["risks"][0]["severity"] = "critical"  # нет такого уровня
    with pytest.raises(ValidationFailed):
        _parse_and_validate(json.dumps(payload))


def test_empty_summary_raises():
    payload = _valid_payload()
    payload["summary"] = ""
    with pytest.raises(ValidationFailed):
        _parse_and_validate(json.dumps(payload))


def test_extra_field_forbidden():
    payload = _valid_payload()
    payload["unexpected"] = "field"
    with pytest.raises(ValidationFailed):
        _parse_and_validate(json.dumps(payload))


def test_blank_list_items_are_stripped():
    payload = _valid_payload()
    payload["goals"] = ["Запустить лендинг", "  ", ""]
    result = _parse_and_validate(json.dumps(payload))
    assert result.goals == ["Запустить лендинг"]


def test_risk_model_direct():
    risk = Risk(risk="X", severity="medium", reason="Y")
    assert risk.severity is Severity.medium
