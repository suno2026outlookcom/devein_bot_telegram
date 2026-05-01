# devein_bot_telegram

Telegram GPT-бот на [aiogram 3](https://docs.aiogram.dev/) и OpenAI Chat Completions API.

Поддерживает многоповоротный диалог с памятью (SQLite), переключение модели (`/model`),
индивидуальный system prompt (`/system`), сброс истории (`/reset`), whitelist пользователей,
обработку длинных ответов и Docker-деплой.

## Возможности

- 💬 Многоповоротный диалог: история (user, assistant) хранится в SQLite на пользователя.
- 🤖 Любая OpenAI-совместимая модель: переключение через `/model`, whitelist моделей в env.
- 📝 `/system` — индивидуальный system prompt; `/system reset` — сброс к дефолту.
- 🔄 `/reset` — очистка истории диалога.
- 👮 Whitelist пользователей (`ALLOWED_USER_IDS`) и admin-команды (`/stats`).
- 🌐 OpenAI-совместимые провайдеры через `OPENAI_BASE_URL` (OpenRouter, Groq, LM Studio…).
- 📨 Авторазбиение ответов длиннее 4096 символов.
- ⌨️ Индикатор «печатает…» во время запроса к LLM.
- 🔁 Ретраи при rate-limit / временных ошибках API.
- 🐳 Готовый Dockerfile + docker-compose, healthcheck и непривилегированный пользователь.

## Структура проекта

```
src/bot/
├── __main__.py        # точка входа: python -m bot
├── main.py            # сборка бота, запуск polling
├── config.py          # Settings на pydantic-settings
├── storage.py         # async SQLite (история, настройки на пользователя)
├── llm.py             # OpenAI клиент + LLMClient протокол
├── utils.py           # split_message, format_models_list
└── handlers/
    ├── filters.py     # AllowedUserFilter
    ├── commands.py    # /start /help /reset /model /system /stats
    └── chat.py        # обработчик произвольного текста → LLM
tests/                 # pytest, асинхронные тесты на storage/utils/config
```

## Быстрый старт (локально)

### Требования
- Python 3.11+ (рекомендуется 3.12)
- Telegram bot token от [@BotFather](https://t.me/BotFather)
- OpenAI API key (https://platform.openai.com/api-keys)

### Установка

```bash
git clone https://github.com/suno2026outlookcom/devein_bot_telegram.git
cd devein_bot_telegram

python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -e ".[dev]"

cp .env.example .env
# отредактируйте .env: впишите BOT_TOKEN и OPENAI_API_KEY
```

### Запуск

```bash
python -m bot
```

Если всё ок, в логах увидите:

```
Bot @your_bot_name (id=...) starting in long-polling mode
```

Откройте бота в Telegram, отправьте `/start` и пообщайтесь.

## Команды бота

| Команда | Описание |
|---|---|
| `/start` | Приветствие и список команд. |
| `/help` | Список команд. |
| `/reset` | Очистить историю диалога. |
| `/model` | Показать доступные модели и текущую. |
| `/model <name>` | Переключиться на модель из whitelist (`LLM_AVAILABLE_MODELS`). |
| `/system` | Показать текущий system prompt. |
| `/system <prompt>` | Задать персональный system prompt. |
| `/system reset` | Сбросить system prompt к дефолту. |
| `/stats` | Статистика бота (только для `ADMIN_USER_IDS`). |

Любое не-команда сообщение передаётся в LLM с учётом истории.

## Конфигурация (`.env`)

| Переменная | Обязат. | Дефолт | Описание |
|---|:-:|---|---|
| `BOT_TOKEN` | ✅ | — | Токен бота от @BotFather. |
| `OPENAI_API_KEY` | ✅ | — | Ключ OpenAI (или совместимого провайдера). |
| `OPENAI_BASE_URL` | | `https://api.openai.com/v1` | Кастомный endpoint для OpenAI-совместимых API. |
| `LLM_MODEL` | | `gpt-4o-mini` | Модель по умолчанию. |
| `LLM_AVAILABLE_MODELS` | | `gpt-4o-mini,gpt-4o,gpt-3.5-turbo` | Whitelist моделей для `/model`. |
| `LLM_TEMPERATURE` | | `0.7` | Температура (0–2). |
| `LLM_MAX_OUTPUT_TOKENS` | | `1024` | Лимит токенов в ответе. |
| `LLM_DEFAULT_SYSTEM_PROMPT` | | См. `.env.example` | System prompt по умолчанию. |
| `HISTORY_MAX_TURNS` | | `20` | Сколько последних (user, assistant) пар хранить в контексте. |
| `DATABASE_PATH` | | `data/bot.sqlite3` | Путь к SQLite-файлу. |
| `ALLOWED_USER_IDS` | | (пусто) | CSV Telegram user_id, которым разрешён бот. Пусто = открыт всем. |
| `ADMIN_USER_IDS` | | (пусто) | CSV админских user_id для `/stats`. |
| `LOG_LEVEL` | | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR`. |

## Запуск в Docker

```bash
cp .env.example .env
# отредактируйте .env
docker compose up -d --build
docker compose logs -f bot
```

База данных живёт в named volume `bot_data` (`/app/data/bot.sqlite3`).

## Деплой

### Fly.io

```bash
fly launch --no-deploy --name devein-bot-telegram
fly secrets set BOT_TOKEN=... OPENAI_API_KEY=...
fly volumes create bot_data --size 1 --region <region>
# в fly.toml добавьте mount: source="bot_data", destination="/app/data"
fly deploy
```

### Railway

1. Импортируйте репозиторий на https://railway.app.
2. Railway автоматически подхватит `Dockerfile`.
3. В переменных окружения задайте `BOT_TOKEN`, `OPENAI_API_KEY` (и при необходимости остальные).
4. Прикрепите volume к `/app/data` для персистентной БД.

### Любой VPS

```bash
git clone https://github.com/suno2026outlookcom/devein_bot_telegram.git
cd devein_bot_telegram
cp .env.example .env  # отредактируйте
docker compose up -d --build
```

## Разработка

```bash
pip install -e ".[dev]"
pre-commit install         # хуки на ruff/format/проверки YAML
ruff check .
ruff format --check .
mypy
pytest
```

CI на GitHub Actions гоняет всё это на Python 3.11 и 3.12 для каждого PR.

## Лицензия

MIT.
