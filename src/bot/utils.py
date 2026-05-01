"""Small helpers shared across handlers."""

from __future__ import annotations

from collections.abc import Iterable

TELEGRAM_MAX_MESSAGE_LENGTH = 4096


def split_message(text: str, limit: int = TELEGRAM_MAX_MESSAGE_LENGTH) -> list[str]:
    """Split *text* into chunks fitting Telegram's per-message length limit.

    Splits on paragraph and line boundaries when possible to keep chunks readable.
    """
    if limit <= 0:
        raise ValueError("limit must be positive")
    if len(text) <= limit:
        return [text] if text else []

    chunks: list[str] = []
    remaining = text
    while len(remaining) > limit:
        cut = _find_cut_point(remaining, limit)
        chunks.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()
    if remaining:
        chunks.append(remaining)
    return chunks


def _find_cut_point(text: str, limit: int) -> int:
    window = text[:limit]
    for separator in ("\n\n", "\n", ". ", " "):
        idx = window.rfind(separator)
        if idx > limit // 2:
            return idx + len(separator)
    return limit


def format_models_list(models: Iterable[str], current: str) -> str:
    lines = []
    for model in models:
        marker = "✓" if model == current else "•"
        lines.append(f"{marker} {model}")
    return "\n".join(lines)
