# The Python environment
FROM ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie-slim AS packages
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Tests and checks. Built only by `npm test` and `npm run check`.
FROM packages AS checks
ENV UV_COMPILE_BYTECODE=0
RUN uv sync --frozen --no-install-project
ENV PYTHONPATH=/app/src PATH=/app/.venv/bin:$PATH
COPY . ./

# What runs. No model is inside: the reader installs them from the settings.
FROM python:3.13-slim-trixie AS engine
RUN useradd --create-home --uid 10001 engine && mkdir -p /data/packs && chown engine /data/packs
WORKDIR /app
COPY --from=packages /app/.venv ./.venv
COPY src ./src
ENV PATH=/app/.venv/bin:$PATH PYTHONPATH=/app/src PYTHONUNBUFFERED=1
USER engine
EXPOSE 8000
CMD ["uvicorn", "engine.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
