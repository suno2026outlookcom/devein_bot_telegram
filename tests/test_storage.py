"""Tests for bot.storage."""

from __future__ import annotations

from bot.storage import Message, Storage


async def test_ensure_user_is_idempotent(storage: Storage) -> None:
    await storage.ensure_user(1)
    await storage.ensure_user(1)
    stats = await storage.stats()
    assert stats["users"] == 1


async def test_set_and_get_model(storage: Storage) -> None:
    assert await storage.get_model(1) is None
    await storage.set_model(1, "gpt-4o-mini")
    assert await storage.get_model(1) == "gpt-4o-mini"
    await storage.set_model(1, "gpt-4o")
    assert await storage.get_model(1) == "gpt-4o"


async def test_set_and_clear_system_prompt(storage: Storage) -> None:
    await storage.set_system_prompt(1, "be concise")
    assert await storage.get_system_prompt(1) == "be concise"
    await storage.set_system_prompt(1, None)
    assert await storage.get_system_prompt(1) is None


async def test_history_round_trip(storage: Storage) -> None:
    await storage.ensure_user(42)
    await storage.append_message(42, Message(role="user", content="hi"))
    await storage.append_message(42, Message(role="assistant", content="hello"))
    await storage.append_message(42, Message(role="user", content="how are you"))
    history = await storage.fetch_recent_messages(42, max_turns=10)
    assert [m.role for m in history] == ["user", "assistant", "user"]
    assert [m.content for m in history] == ["hi", "hello", "how are you"]


async def test_history_respects_max_turns(storage: Storage) -> None:
    await storage.ensure_user(1)
    for i in range(10):
        await storage.append_message(1, Message(role="user", content=f"u{i}"))
        await storage.append_message(1, Message(role="assistant", content=f"a{i}"))
    history = await storage.fetch_recent_messages(1, max_turns=2)
    # max_turns=2 -> at most 4 rows
    assert len(history) == 4
    assert history[0].content == "u8"
    assert history[-1].content == "a9"


async def test_fetch_recent_with_zero_max_turns(storage: Storage) -> None:
    await storage.ensure_user(1)
    await storage.append_message(1, Message(role="user", content="hi"))
    assert await storage.fetch_recent_messages(1, max_turns=0) == []


async def test_clear_history(storage: Storage) -> None:
    await storage.ensure_user(1)
    await storage.append_message(1, Message(role="user", content="hi"))
    await storage.append_message(1, Message(role="assistant", content="hello"))
    deleted = await storage.clear_history(1)
    assert deleted == 2
    assert await storage.fetch_recent_messages(1, max_turns=10) == []
