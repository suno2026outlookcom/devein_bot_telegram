"""Bot startup and lifecycle."""

from __future__ import annotations

import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from loguru import logger

from bot.config import Settings, get_settings
from bot.handlers import build_router
from bot.handlers.filters import AllowedUserFilter
from bot.llm import LLMClient, OpenAIClient
from bot.storage import Storage


def _configure_logging(level: str) -> None:
    logger.remove()
    logger.add(sys.stderr, level=level, backtrace=False, diagnose=False)


async def run() -> None:
    settings = get_settings()
    _configure_logging(settings.log_level)

    storage = Storage(settings.database_path)
    await storage.init()

    llm: LLMClient = OpenAIClient(
        api_key=settings.openai_api_key.get_secret_value(),
        base_url=settings.openai_base_url,
    )

    bot = Bot(
        token=settings.bot_token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher()
    dispatcher["storage"] = storage
    dispatcher["settings"] = settings
    dispatcher["llm"] = llm

    router = build_router()
    router.message.filter(AllowedUserFilter(settings))
    dispatcher.include_router(router)

    me = await bot.get_me()
    logger.info("Bot @{} (id={}) starting in long-polling mode", me.username, me.id)

    try:
        await dispatcher.start_polling(bot, allowed_updates=dispatcher.resolve_used_update_types())
    finally:
        logger.info("Shutting down")
        await bot.session.close()
        if isinstance(llm, OpenAIClient):
            await llm.aclose()


__all__ = ["Settings", "run"]
