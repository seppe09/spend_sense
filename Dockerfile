FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

WORKDIR /app

# 1. Install dependencies first for layer caching
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

# 2. Copy the rest of the application
COPY . .

EXPOSE 8000