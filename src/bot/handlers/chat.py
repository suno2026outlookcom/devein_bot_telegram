"""Default chat handler: forwards user text to the LLM and replies."""

from __future__ import annotations

import asyncio

from aiogram import F, Router
from aiogram.enums import ChatAction
from aiogram.types import Message
from loguru import logger

from bot.config import Settings
from bot.llm import LLMClient
from bot.storage import Message as ChatMessage
from bot.storage import Storage
from bot.utils import split_message

router = Router(name="chat")


@router.message(F.text & ~F.text.startswith("/"))
async def handle_text(
    message: Message,
    storage: Storage,
    settings: Settings,
    llm: LLMClient,
) -> None:
    user = message.from_user
    if user is None or message.text is None:
        return

    user_text = message.text.strip()
    if not user_text:
        return

    await storage.ensure_user(user.id)
    model = await storage.get_model(user.id) or settings.llm_model
    system_prompt = await storage.get_system_prompt(user.id) or settings.llm_default_system_prompt

    history = await storage.fetch_recent_messages(user.id, settings.history_max_turns)
    user_message = ChatMessage(role="user", content=user_text)

    payload: list[ChatMessage] = [ChatMessage(role="system", content=system_prompt)]
    payload.extend(history)
    payload.append(user_message)

    typing_task = asyncio.create_task(_keep_typing(message))
    try:
        response = await llm.complete(
            payload,
            model=model,
            temperature=settings.llm_temperature,
            max_output_tokens=settings.llm_max_output_tokens,
        )
    except Exception:
        logger.exception("LLM call failed for user_id={}", user.id)
        await message.answer(
            "⚠️ Не удалось получить ответ от модели. Попробуйте ещё раз через минуту."
        )
        return
    finally:
        typing_task.cancel()

    answer = response.text or "(модель вернула пустой ответ)"
    await storage.append_message(user.id, user_message)
    await storage.append_message(user.id, ChatMessage(role="assistant", content=answer))

    for chunk in split_message(answer):
        await message.answer(chunk)

    logger.info(
        "Reply sent: user_id={} model={} prompt_tokens={} completion_tokens={}",
        user.id,
        response.model,
        response.prompt_tokens,
        response.completion_tokens,
    )


async def _keep_typing(message: Message) -> None:
    """Send the 'typing...' chat action periodically until cancelled."""
    try:
        while True:
            await message.bot.send_chat_action(  # type: ignore[union-attr]
                chat_id=message.chat.id, action=ChatAction.TYPING
            )
            await asyncio.sleep(4)
    except asyncio.CancelledError:
        pass
