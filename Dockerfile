# syntax=docker/dockerfile:1

FROM python:3.12-slim AS build
RUN python -m venv /venv
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip /venv/bin/pip install --timeout 300 --retries 10 -r requirements.txt

FROM build AS build-tools
COPY requirements-tools.txt .
RUN --mount=type=cache,target=/root/.cache/pip /venv/bin/pip install --timeout 300 --retries 10 -r requirements-tools.txt

FROM python:3.12-slim AS base
ENV PATH=/venv/bin:$PATH PYTHONPATH=/app/src:/app \
    PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN useradd --system --uid 10001 --no-create-home app
COPY src ./src

# Benchmarks, baselines and graphs.
FROM base AS tools
ENV MPLCONFIGDIR=/tmp/mpl
COPY --from=build-tools /venv /venv
COPY bench ./bench
USER app

# API, workers, mock LLM and Flower. Kept last so it is the default target.
FROM base AS runtime
COPY --from=build /venv /venv
USER app
