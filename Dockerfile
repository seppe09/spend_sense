FROM ghcr.io/astral-sh/uv:python3.13-bookworm-slim@sha256:531f855bda2c73cd6ef67d56b733b357cea384185b3022bd09f05e002cd144ca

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

# 3. Collect static assets for WhiteNoise at build time
RUN DJANGO_DEBUG=False \
    DJANGO_SECRET_KEY=build-time-only-not-used-at-runtime-0123456789abcdef \
    python manage.py collectstatic --noinput

# 4. Run as a dedicated non-root user
RUN groupadd --system app \
    && useradd --system --gid app --home-dir /app --no-create-home app \
    && mkdir -p /app/media \
    && chown -R app:app /app

USER app

EXPOSE 8000

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "60"]