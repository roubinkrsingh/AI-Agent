from __future__ import annotations

import asyncio
import json

from pydantic import BaseModel, Field

from app.core.config import Settings


class JsxValidationError(RuntimeError):
    pass


class JsxValidationReport(BaseModel):
    valid: bool
    errors: list[str] = Field(default_factory=list)
    components: list[str] = Field(default_factory=list)


class JsxValidator:
    def __init__(self, settings: Settings) -> None:
        self._node_binary = settings.node_binary
        self._script_path = settings.jsx_validator_script

    async def validate(self, jsx: str) -> JsxValidationReport:
        process = await asyncio.create_subprocess_exec(
            self._node_binary,
            str(self._script_path),
            stdin=asyncio.subprocess.PIPE,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await process.communicate(jsx.encode("utf-8"))

        if process.returncode != 0:
            error_output = stderr.decode("utf-8").strip() or "Unknown JSX validator failure."
            raise JsxValidationError(error_output)

        payload = stdout.decode("utf-8").strip()
        try:
            return JsxValidationReport.model_validate(json.loads(payload))
        except json.JSONDecodeError as exc:
            raise JsxValidationError("JSX validator returned malformed JSON.") from exc

