from __future__ import annotations

import asyncio
import json
from typing import Any

import boto3

from app.core.config import Settings
from app.models.chart import ChartType

ALLOWED_COMPONENTS = [
    "ResponsiveContainer",
    "BarChart",
    "Bar",
    "LineChart",
    "Line",
    "PieChart",
    "Pie",
    "Cell",
    "AreaChart",
    "Area",
    "CartesianGrid",
    "XAxis",
    "YAxis",
    "Tooltip",
    "Legend",
]

SYSTEM_PROMPT = """You generate Recharts JSX and nothing else.

Strict output requirements:
- Return only a single root JSX element.
- Do not return markdown, backticks, prose, comments, imports, exports, or semicolons.
- Do not declare functions, components, hooks, classes, or variables.
- Do not include event handlers, fetch, axios, script tags, iframe tags, eval, or dangerouslySetInnerHTML.
- Use only the provided `data` variable for chart data.
- Use only these Recharts components: ResponsiveContainer, BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, AreaChart, Area, CartesianGrid, XAxis, YAxis, Tooltip, Legend.
- Use a chart that matches the requested chart type exactly.
- Prefer readable axes, tooltip, legend, and a responsive layout.
- Every JSX attribute must be a string literal, number literal, boolean literal, object literal, array literal, or `data`.
"""


class BedrockChartLLM:
    def __init__(self, settings: Settings) -> None:
        client_kwargs: dict[str, Any] = {
            "service_name": "bedrock-runtime",
            "region_name": settings.aws_region,
            "aws_access_key_id": settings.aws_access_key_id,
            "aws_secret_access_key": settings.aws_secret_access_key,
        }
        if settings.aws_session_token:
            client_kwargs["aws_session_token"] = settings.aws_session_token

        self._client = boto3.client(**client_kwargs)
        self._model = settings.bedrock_model_id
        self._max_tokens = settings.bedrock_max_tokens
        self._temperature = settings.llm_temperature

    async def generate_chart_jsx(
        self,
        *,
        chart_type: ChartType,
        title: str,
        dataset_summary: dict[str, Any],
    ) -> str:
        prompt = self._build_generation_prompt(
            chart_type=chart_type,
            title=title,
            dataset_summary=dataset_summary,
        )
        return await self._run_prompt(prompt)

    async def repair_chart_jsx(
        self,
        *,
        chart_type: ChartType,
        title: str,
        dataset_summary: dict[str, Any],
        invalid_jsx: str,
        validation_errors: list[str],
    ) -> str:
        prompt = self._build_repair_prompt(
            chart_type=chart_type,
            title=title,
            dataset_summary=dataset_summary,
            invalid_jsx=invalid_jsx,
            validation_errors=validation_errors,
        )
        return await self._run_prompt(prompt)

    async def _run_prompt(self, prompt: str) -> str:
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": self._max_tokens,
            "temperature": self._temperature,
            "system": SYSTEM_PROMPT,
            "messages": [
                {
                    "role": "user",
                    "content": [{"type": "text", "text": prompt}],
                }
            ],
        }

        response = await asyncio.to_thread(
            self._client.invoke_model,
            modelId=self._model,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(request_body),
        )
        response_body = json.loads(response["body"].read())
        content = response_body.get("content", [])
        return "".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        ).strip()

    def _build_generation_prompt(
        self,
        *,
        chart_type: ChartType,
        title: str,
        dataset_summary: dict[str, Any],
    ) -> str:
        return f"""Generate a Recharts JSX visualization.

Requested chart type: {chart_type}
Requested title: {title}
Allowed components: {", ".join(ALLOWED_COMPONENTS)}

Dataset summary:
{json.dumps(dataset_summary, indent=2)}

Use the column names from the dataset summary to choose the best keys.
Prefer a clean, conventional chart structure for the requested chart type.
Return only JSX.
"""

    def _build_repair_prompt(
        self,
        *,
        chart_type: ChartType,
        title: str,
        dataset_summary: dict[str, Any],
        invalid_jsx: str,
        validation_errors: list[str],
    ) -> str:
        return f"""Repair the following Recharts JSX so it satisfies every rule.

Requested chart type: {chart_type}
Requested title: {title}
Allowed components: {", ".join(ALLOWED_COMPONENTS)}

Dataset summary:
{json.dumps(dataset_summary, indent=2)}

Validation errors:
{json.dumps(validation_errors, indent=2)}

Invalid JSX:
{invalid_jsx}

Return only the corrected JSX.
"""
