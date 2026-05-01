"""Command handlers: /start, /help, /reset, /model, /system, /stats."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from bot.config import Settings
from bot.storage import Storage
from bot.utils import format_models_list

router = Router(name="commands")


HELP_TEXT = (
    "🤖 <b>GPT Telegram bot</b>\n\n"
    "Просто напишите сообщение — отвечу через LLM с учётом истории нашего диалога.\n\n"
    "<b>Команды:</b>\n"
    "/start — приветствие\n"
    "/help — это сообщение\n"
    "/reset — очистить историю диалога\n"
    "/model — показать или сменить модель\n"
    "/system — показать или задать system prompt\n"
    "/stats — статистика бота (только админ)\n"
)


@router.message(Command("start"))
async def cmd_start(message: Message) -> None:
    user = message.from_user
    name = user.full_name if user else "there"
    await message.answer(
        f"Привет, {name}! 👋\n\n" + HELP_TEXT,
        parse_mode="HTML",
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT, parse_mode="HTML")


@router.message(Command("reset"))
async def cmd_reset(message: Message, storage: Storage) -> None:
    user = message.from_user
    if user is None:
        return
    deleted = await storage.clear_history(user.id)
    await message.answer(f"История очищена ({deleted} сообщ.). Можно начинать новый диалог.")


@router.message(Command("model"))
async def cmd_model(
    message: Message,
    command: CommandObject,
    storage: Storage,
    settings: Settings,
) -> None:
    user = message.from_user
    if user is None:
        return

    available = settings.available_models()
    current = await storage.get_model(user.id) or settings.llm_model

    if not command.args:
        await message.answer(
            "Доступные модели:\n"
            f"{format_models_list(available, current)}\n\n"
            "Сменить: <code>/model &lt;имя&gt;</code>",
            parse_mode="HTML",
        )
        return

    requested = command.args.strip()
    if requested not in available:
        await message.answer(
            f"Модель <code>{requested}</code> не разрешена. Доступные: {', '.join(available)}.",
            parse_mode="HTML",
        )
        return

    await storage.set_model(user.id, requested)
    await message.answer(f"Модель переключена на <code>{requested}</code>.", parse_mode="HTML")


@router.message(Command("system"))
async def cmd_system(
    message: Message,
    command: CommandObject,
    storage: Storage,
    settings: Settings,
) -> None:
    user = message.from_user
    if user is None:
        return

    if command.args is None:
        current = await storage.get_system_prompt(user.id) or settings.llm_default_system_prompt
        await message.answer(
            "Текущий system prompt:\n"
            f"<blockquote>{current}</blockquote>\n\n"
            "Задать: <code>/system новый промпт</code>\n"
            "Сбросить к дефолту: <code>/system reset</code>",
            parse_mode="HTML",
        )
        return

    arg = command.args.strip()
    if arg.lower() == "reset":
        await storage.set_system_prompt(user.id, None)
        await message.answer("System prompt сброшен к дефолту.")
        return

    await storage.set_system_prompt(user.id, arg)
    await message.answer("Новый system prompt сохранён.")


@router.message(Command("stats"), F.from_user.as_("user"))
async def cmd_stats(message: Message, storage: Storage, settings: Settings) -> None:
    user = message.from_user
    if user is None or not settings.is_admin(user.id):
        await message.answer("Команда доступна только администраторам.")
        return
    stats = await storage.stats()
    await message.answer(
        "📊 Статистика:\n"
        f"• Пользователей: {stats['users']}\n"
        f"• Сообщений всего: {stats['messages']}",
    )
