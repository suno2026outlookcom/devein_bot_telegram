"""Aiogram routers grouped by responsibility."""

from aiogram import Router

from bot.handlers import chat, commands

__all__ = ["build_router"]


def build_router() -> Router:
    """Combine sub-routers in the right order (commands before generic chat)."""
    root = Router(name="root")
    root.include_router(commands.router)
    root.include_router(chat.router)
    return root
