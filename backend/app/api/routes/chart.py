from __future__ import annotations

import logging
from functools import lru_cache

from fastapi import APIRouter, HTTPException

from app.core.config import get_settings
from app.models.chart import ChartGenerationRequest, ChartGenerationResponse
from app.services.chart_generator import ChartGenerationFailure, ChartGeneratorService
from app.services.llm import BedrockChartLLM
from app.utils.jsx_validator import JsxValidator

router = APIRouter()
logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def get_chart_generator_service() -> ChartGeneratorService:
    settings = get_settings()
    return ChartGeneratorService(
        llm_client=BedrockChartLLM(settings),
        jsx_validator=JsxValidator(settings),
        max_retries=settings.llm_max_retries,
    )


@router.post("/generate-chart", response_model=ChartGenerationResponse)
async def generate_chart(payload: ChartGenerationRequest) -> ChartGenerationResponse:
    try:
        return await get_chart_generator_service().generate_chart(payload)
    except ChartGenerationFailure as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"message": exc.message, "issues": exc.details},
        ) from exc
    except Exception as exc:  # pragma: no cover - defensive production guard
        logger.exception("Unexpected chart generation error: %s", exc)
        raise HTTPException(
            status_code=500,
            detail={"message": "Unexpected server error while generating chart JSX."},
        ) from exc
