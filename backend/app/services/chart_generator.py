from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.models.chart import ChartGenerationRequest, ChartGenerationResponse
from app.utils.athena import (
    AthenaNormalizationError,
    infer_chart_title,
    normalize_athena_result,
    summarize_dataset,
)
from app.utils.jsx_security import scan_jsx_security
from app.utils.jsx_validator import JsxValidationError, JsxValidator


@dataclass
class ChartGenerationFailure(Exception):
    message: str
    status_code: int = 400
    details: list[str] = field(default_factory=list)


class ChartGeneratorService:
    def __init__(
        self,
        *,
        llm_client: Any,
        jsx_validator: JsxValidator,
        max_retries: int,
    ) -> None:
        self._llm_client = llm_client
        self._jsx_validator = jsx_validator
        self._max_retries = max_retries

    async def generate_chart(self, request: ChartGenerationRequest) -> ChartGenerationResponse:
        try:
            data = normalize_athena_result(request.athena_result)
        except AthenaNormalizationError as exc:
            raise ChartGenerationFailure(str(exc), status_code=422) from exc

        title = request.title or infer_chart_title(data, request.chart_type)
        dataset_summary = summarize_dataset(data)

        jsx = await self._llm_client.generate_chart_jsx(
            chart_type=request.chart_type,
            title=title,
            dataset_summary=dataset_summary,
        )

        for attempt in range(self._max_retries + 1):
            cleaned_jsx = _normalize_model_output(jsx)
            issues = scan_jsx_security(cleaned_jsx)

            if not issues:
                try:
                    report = await self._jsx_validator.validate(cleaned_jsx)
                    issues.extend(report.errors)
                except JsxValidationError as exc:
                    issues.append(str(exc))

            if not issues:
                return ChartGenerationResponse(
                    title=title,
                    chart_type=request.chart_type,
                    jsx=cleaned_jsx,
                    data=data,
                )

            if attempt >= self._max_retries:
                raise ChartGenerationFailure(
                    "Unable to produce safe, valid chart JSX after retries.",
                    status_code=502,
                    details=list(dict.fromkeys(issues)),
                )

            jsx = await self._llm_client.repair_chart_jsx(
                chart_type=request.chart_type,
                title=title,
                dataset_summary=dataset_summary,
                invalid_jsx=cleaned_jsx,
                validation_errors=list(dict.fromkeys(issues)),
            )

        raise ChartGenerationFailure("Unexpected chart generation failure.", status_code=500)


def _normalize_model_output(raw_output: str) -> str:
    cleaned = raw_output.strip()
    if cleaned.startswith("```"):
        lines = [line for line in cleaned.splitlines() if not line.strip().startswith("```")]
        cleaned = "\n".join(lines).strip()
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    return cleaned
