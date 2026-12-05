FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt \
    && useradd --system --no-create-home northway

COPY app ./app
COPY alembic.ini .
COPY migrations ./migrations

USER northway
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && python -m app.corridors.load && python -m app.operations.load && exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]
