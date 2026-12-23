FROM python:3.13-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/app/.venv/bin:$PATH"

RUN useradd --system --create-home --uid 1000 pista

WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY --chown=pista:pista . .

USER pista
EXPOSE 8000

CMD ["gunicorn", "pista_project.wsgi:application", "--bind", "0.0.0.0:8000"]
