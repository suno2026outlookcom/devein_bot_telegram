"""Aiogram filters used across handlers."""

from __future__ import annotations

from aiogram.filters import Filter
from aiogram.types import Message

from bot.config import Settings


class AllowedUserFilter(Filter):
    """Pass only messages from whitelisted users (or any user when whitelist is empty)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def __call__(self, message: Message) -> bool:
        user = message.from_user
        if user is None:
            return False
        return self._settings.is_user_allowed(user.id)
