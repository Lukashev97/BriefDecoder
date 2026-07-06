"""Эндпоинты работы с брифами."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import Settings, get_settings
from ..db import get_session
from ..models import DecodeRun
from ..providers import build_provider
from ..providers.base import LLMProvider
from ..schemas import (
    BriefResult,
    DecodeRequest,
    RunResponse,
    RunStatus,
    SafeError,
)
from ..services.decoder import decode_brief

router = APIRouter(prefix="/v1/briefs", tags=["briefs"])


def get_provider(settings: Settings = Depends(get_settings)) -> LLMProvider:
    """Провайдер LLM. В тестах переопределяется через dependency_overrides."""
    return build_provider(settings)


def _to_response(run: DecodeRun) -> RunResponse:
    result = BriefResult.model_validate(run.result) if run.result else None
    error = (
        SafeError(code=run.error_code, message=run.error_message)
        if run.error_code
        else None
    )
    return RunResponse(
        id=run.id,
        status=RunStatus(run.status),
        input_text=run.input_text,
        result=result,
        error=error,
        created_at=run.created_at,
        updated_at=run.updated_at,
    )


@router.post("/decode", response_model=RunResponse)
async def decode(
    payload: DecodeRequest,
    provider: LLMProvider = Depends(get_provider),
    session: AsyncSession = Depends(get_session),
) -> RunResponse:
    """Разобрать бриф.

    Сбои провайдера/валидации не отдаются как HTTP 5xx — они сохраняются в run
    со статусом `failed` и безопасным описанием ошибки. Клиент всегда получает
    прогон, по которому видно, что пошло не так.
    """
    run = await decode_brief(text=payload.text, provider=provider, session=session)
    return _to_response(run)


@router.get("/runs/{run_id}", response_model=RunResponse)
async def get_run(
    run_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> RunResponse:
    run = await session.get(DecodeRun, run_id)
    if run is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Run not found"
        )
    return _to_response(run)
