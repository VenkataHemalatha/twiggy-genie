FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Create a non-root application user
RUN groupadd --system appgroup \
    && useradd --system \
       --gid appgroup \
       --create-home \
       appuser

# Upgrade packaging tools to the verified setuptools version
RUN python -m pip install \
    --no-cache-dir \
    --upgrade \
    setuptools==84.2.1

# Install application dependencies
COPY requirements.txt .

RUN python -m pip install \
    --no-cache-dir \
    -r requirements.txt \
    && python -m pip check

# Copy application source code
COPY --chown=appuser:appgroup app ./app
COPY alembic ./alembic
COPY alembic.ini ./alembic.ini
COPY scripts ./scripts

# Run application without root privileges
USER appuser

EXPOSE 8000

# Container health monitoring
HEALTHCHECK --interval=30s \
    --timeout=5s \
    --start-period=15s \
    --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.getenv('PORT', '8000') + '/health', timeout=3)" || exit 1

# Start FastAPI application
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
