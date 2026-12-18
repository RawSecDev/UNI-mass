FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libglib2.0-0 libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz0b libfontconfig1 \
    && rm -rf /var/lib/apt/lists/*

# uv for fast dependency installs
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY requirements.txt .
RUN uv pip install --system -r requirements.txt

COPY . .

# Compose overrides this (runserver dev / celery worker). On Render the
# Dockerfile CMD is used directly: migrate, optionally seed demo data, then
# serve via gunicorn.
CMD ["sh", "-c", "python manage.py init_storage && python manage.py migrate --noinput && if [ \"${SEED_DEMO:-0}\" = \"1\" ]; then python manage.py create_platform_owner --email \"${OWNER_EMAIL:-owner@test.dev}\" --username \"${OWNER_USERNAME:-owner}\" --password \"${OWNER_PASSWORD:-Test@12345}\" && python manage.py seed_uaf_demo; fi && gunicorn config.wsgi:application --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 120"]
