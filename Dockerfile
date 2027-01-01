# The interface
FROM node:24-bookworm-slim AS interface
WORKDIR /interface
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# The Python environment
FROM ghcr.io/astral-sh/uv:0.13.7-python3.13-trixie-slim AS packages
ENV UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PYTHON_DOWNLOADS=never
WORKDIR /app
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Tests and checks. Built only by `npm test` and `npm run check`.
FROM packages AS checks
ENV UV_COMPILE_BYTECODE=0
RUN uv sync --frozen --no-install-project
ENV PYTHONPATH=/app/src PATH=/app/.venv/bin:$PATH
COPY backend/ ./
# A new volume takes the owner of this folder, and the finished image writes as user 10001.
RUN mkdir -p /data/library && chown 10001 /data/library

# What runs
FROM python:3.13-slim-trixie AS reader
RUN useradd --create-home --uid 10001 reader && mkdir -p /data/library && chown reader /data/library
WORKDIR /app
COPY --from=packages /app/.venv ./.venv
COPY backend/src ./src
COPY backend/migrations ./migrations
COPY --from=interface /interface/dist ./site
ENV PATH=/app/.venv/bin:$PATH PYTHONPATH=/app/src PYTHONUNBUFFERED=1 READER_SITE=/app/site
USER reader
EXPOSE 8000
CMD ["uvicorn", "reader.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
