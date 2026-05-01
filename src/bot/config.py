"""Application settings loaded from environment / .env file."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


def _split_csv(value: str | list[str] | None) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    return [item.strip() for item in str(value).split(",") if item.strip()]


class Settings(BaseSettings):
    """Runtime configuration for the bot."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    bot_token: SecretStr = Field(..., description="Telegram bot token from @BotFather")
    openai_api_key: SecretStr = Field(..., description="OpenAI API key")
    openai_base_url: str | None = Field(
        default=None,
        description="Override OpenAI base URL for compatible providers.",
    )

    llm_model: str = Field(default="gpt-4o-mini")
    llm_available_models: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"]
    )
    llm_temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    llm_max_output_tokens: int = Field(default=1024, ge=16, le=32_000)
    llm_default_system_prompt: str = Field(default="You are a helpful assistant. Answer concisely.")

    history_max_turns: int = Field(default=20, ge=0, le=200)

    database_path: Path = Field(default=Path("data/bot.sqlite3"))

    allowed_user_ids: Annotated[list[int], NoDecode] = Field(default_factory=list)
    admin_user_ids: Annotated[list[int], NoDecode] = Field(default_factory=list)

    log_level: str = Field(default="INFO")

    @field_validator("llm_available_models", mode="before")
    @classmethod
    def _validate_models(cls, value: object) -> list[str]:
        return _split_csv(value if isinstance(value, str | list) else None)

    @field_validator("allowed_user_ids", "admin_user_ids", mode="before")
    @classmethod
    def _validate_user_ids(cls, value: object) -> list[int]:
        items = _split_csv(value if isinstance(value, str | list) else None)
        return [int(item) for item in items]

    @field_validator("log_level", mode="after")
    @classmethod
    def _validate_log_level(cls, value: str) -> str:
        normalized = value.upper()
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        if normalized not in allowed:
            raise ValueError(f"log_level must be one of {sorted(allowed)}, got {value!r}")
        return normalized

    @field_validator("llm_model", mode="after")
    @classmethod
    def _ensure_default_in_available(cls, value: str) -> str:
        return value.strip()

    def model_is_allowed(self, model: str) -> bool:
        return model in self.available_models()

    def available_models(self) -> list[str]:
        models = list(self.llm_available_models)
        if self.llm_model not in models:
            models.insert(0, self.llm_model)
        return models

    def is_user_allowed(self, user_id: int) -> bool:
        if not self.allowed_user_ids:
            return True
        return user_id in self.allowed_user_ids

    def is_admin(self, user_id: int) -> bool:
        return user_id in self.admin_user_ids


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
