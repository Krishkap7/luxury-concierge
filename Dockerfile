FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install system deps (psycopg needs libpq, fastapi wants build-essential for some wheels)
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential libpq-dev curl \
    && rm -rf /var/lib/apt/lists/*

# Copy project metadata + source
COPY pyproject.toml README.md ./
COPY src ./src
COPY alembic ./alembic
COPY alembic.ini ./

RUN pip install --upgrade pip && pip install .

EXPOSE 8000

# Default: run migrations then serve. Override CMD for workers / one-shot jobs.
CMD ["sh", "-c", "alembic upgrade head && uvicorn concierge.api:app --host 0.0.0.0 --port ${PORT:-8000}"]
