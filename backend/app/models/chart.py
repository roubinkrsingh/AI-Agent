from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

ChartType = Literal["bar", "line", "pie", "area"]


class ChartGenerationRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="forbid")

    athena_result: Any = Field(alias="athenaResult")
    chart_type: ChartType = Field(alias="chartType")
    title: Optional[str] = Field(default=None, max_length=120)


class ChartGenerationResponse(BaseModel):
    title: str
    chart_type: ChartType = Field(alias="chartType")
    jsx: str
    data: list[dict[str, Any]]

    model_config = ConfigDict(populate_by_name=True)
