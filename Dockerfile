FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN pip install --upgrade pip && pip wheel --wheel-dir /wheels .

FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN groupadd --system --gid 1001 bot \
    && useradd --system --uid 1001 --gid bot --create-home --home-dir /home/bot bot \
    && mkdir -p /app/data \
    && chown -R bot:bot /app

COPY --from=builder /wheels /wheels
RUN pip install --no-index --find-links=/wheels devein-bot-telegram \
    && rm -rf /wheels

USER bot

VOLUME ["/app/data"]

CMD ["python", "-m", "bot"]
