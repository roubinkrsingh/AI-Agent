from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Optional, Union

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Chart Rendering API"
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    aws_access_key_id: str = Field(..., alias="AWS_ACCESS_KEY_ID")
    aws_secret_access_key: str = Field(..., alias="AWS_SECRET_ACCESS_KEY")
    aws_session_token: Optional[str] = Field(default=None, alias="AWS_SESSION_TOKEN")
    aws_region: str = Field(default="us-east-1", alias="AWS_REGION")
    bedrock_model_id: str = Field(..., alias="BEDROCK_MODEL_ID")
    bedrock_max_tokens: int = Field(default=1200, alias="BEDROCK_MAX_TOKENS")
    llm_temperature: float = Field(default=0.1, alias="LLM_TEMPERATURE")
    llm_max_retries: int = Field(default=2, alias="LLM_MAX_RETRIES")

    backend_cors_origins: list[str] = Field(
        default_factory=lambda: ["*"],
        alias="BACKEND_CORS_ORIGINS",
    )
    node_binary: str = Field(default="node", alias="NODE_BINARY")

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @field_validator("backend_cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Union[str, list[str]]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def backend_root(self) -> Path:
        return Path(__file__).resolve().parents[2]

    @property
    def project_root(self) -> Path:
        return Path(__file__).resolve().parents[3]

    @property
    def jsx_validator_script(self) -> Path:
        return self.backend_root / "scripts" / "validate_jsx.mjs"

    @property
    def cors_allow_credentials(self) -> bool:
        return "*" not in self.backend_cors_origins


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
