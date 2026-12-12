FROM python:3.12-slim
 
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
 
WORKDIR /srv
 
COPY pyproject.toml alembic.ini ./
COPY app ./app
COPY migrations ./migrations
RUN pip install --no-cache-dir .
 
# Run as an unprivileged user. No .env and no secret is copied into the image:
# configuration is injected at runtime by Docker Compose.
RUN useradd --system --no-create-home appuser
USER appuser
 
EXPOSE 8000
# Apply the database migrations, then start the API. Alembic does nothing if the
# database is already up to date, so restarting the container is safe.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
 