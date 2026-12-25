# The API, the worker and the stand-ins, from api/. For the proof setup only, not a deploy setting.
FROM python:3.14-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.8 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/venv UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never \
    PATH=/venv/bin:$PATH PYTHONUNBUFFERED=1
WORKDIR /lotline/api
COPY api/pyproject.toml api/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY api/ ./
