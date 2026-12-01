FROM python:3.12-slim AS builder
WORKDIR /build
COPY requirements.txt .
RUN pip wheel --no-cache-dir -r requirements.txt -w /wheels

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /srv
COPY --from=builder /wheels /wheels
COPY requirements.txt .
RUN pip install --no-index --find-links=/wheels -r requirements.txt && rm -rf /wheels && useradd --create-home prices
COPY app app
COPY celery_app celery_app
COPY alembic alembic
COPY alembic.ini .
USER prices
CMD ["uvicorn","app.main:create_app","--factory","--host","0.0.0.0","--port","8000"]
