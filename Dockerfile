FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Статику собираем при сборке образа (SECRET_KEY здесь временный, только для этой команды)
RUN SECRET_KEY=build-only python manage.py collectstatic --noinput \
    && useradd --create-home app \
    && mkdir -p /app/media \
    && chown -R app:app /app/media

USER app
EXPOSE 8000

# Миграции при старте, затем сервер. Файла-скрипта нет намеренно:
# так не бывает проблем с Windows-переводами строк (CRLF) внутри Linux-контейнера.
CMD ["sh", "-c", "python manage.py migrate --noinput && gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3"]
