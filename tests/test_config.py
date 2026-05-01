"""Tests for bot.config."""

from __future__ import annotations

import pytest

from bot.config import Settings


def _build(monkeypatch: pytest.MonkeyPatch, **overrides: str) -> Settings:
    monkeypatch.setenv("BOT_TOKEN", "test-token")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    for key, value in overrides.items():
        monkeypatch.setenv(key.upper(), value)
    return Settings(_env_file=None)  # type: ignore[call-arg]


def test_minimum_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    s = _build(monkeypatch)
    assert s.bot_token.get_secret_value() == "test-token"
    assert s.openai_api_key.get_secret_value() == "test-key"
    assert s.llm_model == "gpt-4o-mini"


def test_user_ids_parsed_from_csv(monkeypatch: pytest.MonkeyPatch) -> None:
    s = _build(monkeypatch, ALLOWED_USER_IDS="1, 2, 3", ADMIN_USER_IDS="42")
    assert s.allowed_user_ids == [1, 2, 3]
    assert s.admin_user_ids == [42]
    assert s.is_user_allowed(1)
    assert not s.is_user_allowed(99)
    assert s.is_admin(42)
    assert not s.is_admin(1)


def test_open_bot_when_whitelist_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    s = _build(monkeypatch)
    assert s.is_user_allowed(123)


def test_available_models_includes_default(monkeypatch: pytest.MonkeyPatch) -> None:
    s = _build(monkeypatch, LLM_AVAILABLE_MODELS="gpt-4o", LLM_MODEL="gpt-4o-mini")
    models = s.available_models()
    assert "gpt-4o-mini" in models
    assert models[0] == "gpt-4o-mini"


def test_log_level_validated(monkeypatch: pytest.MonkeyPatch) -> None:
    s = _build(monkeypatch, LOG_LEVEL="debug")
    assert s.log_level == "DEBUG"
    with pytest.raises(ValueError):
        _build(monkeypatch, LOG_LEVEL="LOUD")


def test_temperature_range(monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(ValueError):
        _build(monkeypatch, LLM_TEMPERATURE="3.0")
