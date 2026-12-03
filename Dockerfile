FROM ghcr.io/astral-sh/uv:latest AS uv

FROM python:3.12-slim

COPY --from=uv /uv /uvx /bin/

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_NO_DEV=1 \
    UV_PYTHON_DOWNLOADS=never \
    PATH="/app/.venv/bin:$PATH" \
    PORT=8000

COPY pyproject.toml uv.lock README.md .python-version ./
COPY src/ ./src/

RUN uv sync --locked --no-dev

RUN useradd --create-home appuser

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn resumematch_ai.api:app --host 0.0.0.0 --port ${PORT:-8000} --workers 1"]