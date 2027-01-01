FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends build-essential && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --upgrade pip \
    && pip install torch --index-url https://download.pytorch.org/whl/cpu \
    && pip install -r /app/backend/requirements.txt

COPY backend /app/backend
COPY scripts /app/scripts
COPY reports /app/reports
COPY data/README.md /app/data/README.md

# The embedding model is downloaded on first assistant request if it is not cached.
EXPOSE 8000

CMD ["sh", "-c", "python scripts/prepare_if_needed.py && uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
