"""Tests for bot.utils."""

from __future__ import annotations

import pytest

from bot.utils import format_models_list, split_message


class TestSplitMessage:
    def test_returns_empty_for_empty_string(self) -> None:
        assert split_message("") == []

    def test_short_text_unchanged(self) -> None:
        assert split_message("hello") == ["hello"]

    def test_splits_on_paragraph(self) -> None:
        text = "a" * 50 + "\n\n" + "b" * 50
        chunks = split_message(text, limit=60)
        assert len(chunks) == 2
        assert chunks[0].startswith("a")
        assert chunks[1].startswith("b")

    def test_splits_on_line(self) -> None:
        text = "a" * 30 + "\n" + "b" * 30
        chunks = split_message(text, limit=40)
        assert len(chunks) == 2

    def test_splits_hard_when_no_separator(self) -> None:
        text = "x" * 100
        chunks = split_message(text, limit=30)
        assert all(len(c) <= 30 for c in chunks)
        assert "".join(chunks) == text

    def test_invalid_limit(self) -> None:
        with pytest.raises(ValueError):
            split_message("x", limit=0)


class TestFormatModelsList:
    def test_marks_current(self) -> None:
        out = format_models_list(["a", "b", "c"], current="b")
        lines = out.splitlines()
        assert lines[0].startswith("•") and "a" in lines[0]
        assert lines[1].startswith("✓") and "b" in lines[1]
        assert lines[2].startswith("•") and "c" in lines[2]
