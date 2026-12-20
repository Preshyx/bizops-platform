FROM python:3.12-slim

# Keep Python output unbuffered for real-time container logs and avoid .pyc files.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/backend

WORKDIR /app

# Install Python dependencies first so Docker caches this layer across code edits.
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy Alembic configuration, migration scripts, application code, and startup script.
COPY alembic.ini ./alembic.ini
COPY backend/migrations/ ./backend/migrations/
COPY backend/app/ ./backend/app/
COPY backend/entrypoint.sh ./entrypoint.sh

# Ensure Unix line endings on the entrypoint script, make it executable, and keep
# application files owned by root (read-only to appuser at runtime).
RUN sed -i 's/\r$//' /app/entrypoint.sh \
    && useradd --create-home --shell /usr/sbin/nologin appuser \
    && chown -R root:root /app \
    && chmod -R u+rwX,go+rX,go-w /app \
    && chmod 0755 /app/entrypoint.sh

USER appuser

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]
