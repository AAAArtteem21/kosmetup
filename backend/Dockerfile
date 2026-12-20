FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN addgroup --system app \
    && adduser --system --ingroup app --home /home/app app \
    && mkdir -p /app/staticfiles /app/media \
    && chown -R app:app /app /home/app

COPY backend/requirements.txt ./requirements.txt
RUN pip install --upgrade pip \
    && pip install -r requirements.txt

COPY --chown=app:app backend/ .

RUN SECRET_KEY=build-only-placeholder python manage.py collectstatic --noinput

USER app
EXPOSE 8000

CMD ["sh", "-c", "exec gunicorn config.wsgi:application --bind=0.0.0.0:${PORT:-8000} --workers=3 --access-logfile=- --error-logfile=- --timeout=120"]
