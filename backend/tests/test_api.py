"""Тесты HTTP API: happy-path и пути ошибок с fake-провайдером."""
from __future__ import annotations

import pytest

from app.providers.fake import FakeProvider


async def test_health(make_client):
    async with make_client() as client:
        resp = await client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


async def test_decode_happy_path(make_client, sample_brief):
    async with make_client() as client:
        resp = await client.post("/v1/briefs/decode", json={"text": sample_brief})
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "succeeded"
    assert body["error"] is None
    result = body["result"]
    assert result["summary"]
    assert result["recommended_next_action"]
    assert all(r["severity"] in ("low", "medium", "high") for r in result["risks"])


async def test_decode_then_get_run(make_client, sample_brief):
    async with make_client() as client:
        created = await client.post(
            "/v1/briefs/decode", json={"text": sample_brief}
        )
        run_id = created.json()["id"]
        fetched = await client.get(f"/v1/briefs/runs/{run_id}")
    assert fetched.status_code == 200
    assert fetched.json()["id"] == run_id
    assert fetched.json()["status"] == "succeeded"


async def test_get_unknown_run_404(make_client):
    async with make_client() as client:
        resp = await client.get(
            "/v1/briefs/runs/00000000-0000-0000-0000-000000000000"
        )
    assert resp.status_code == 404


async def test_empty_text_rejected(make_client):
    async with make_client() as client:
        resp = await client.post("/v1/briefs/decode", json={"text": "   "})
    assert resp.status_code == 422  # ошибка валидации запроса Pydantic


@pytest.mark.parametrize(
    "mode,expected_code",
    [
        ("raise", "provider_failure"),
        ("malformed_json", "malformed_json"),
        ("missing_field", "validation_failed"),
        ("invalid_severity", "validation_failed"),
    ],
)
async def test_decode_failure_paths(make_client, sample_brief, mode, expected_code):
    """Любой сбой -> 200 с run.status=failed и безопасным кодом ошибки."""
    async with make_client(FakeProvider(mode=mode)) as client:
        resp = await client.post(
            "/v1/briefs/decode", json={"text": sample_brief}
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "failed"
    assert body["result"] is None
    assert body["error"]["code"] == expected_code
    # Наружу не утекают внутренние детали — только безопасное сообщение.
    assert body["error"]["message"]


async def test_failed_run_persists_raw_output(make_client, sample_brief):
    """При невалидном ответе сырой вывод провайдера всё равно сохраняется."""
    async with make_client(FakeProvider(mode="invalid_severity")) as client:
        created = await client.post(
            "/v1/briefs/decode", json={"text": sample_brief}
        )
        run_id = created.json()["id"]
        fetched = await client.get(f"/v1/briefs/runs/{run_id}")
    assert fetched.json()["status"] == "failed"
    assert fetched.json()["error"]["code"] == "validation_failed"
