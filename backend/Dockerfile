# Production image for the POST-WRKT API (suitable for Railway).
# Photos live in object storage (R2/S3), never on this container's disk.
FROM python:3.12-slim

WORKDIR /app

# Install dependencies first for better layer caching.
COPY pyproject.toml ./
RUN pip install --no-cache-dir ".[postgres]"

COPY . .

# Railway provides $PORT. Migrations run on release (see README), not here.
ENV PORT=8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
