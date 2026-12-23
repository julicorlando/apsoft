#!/bin/sh
set -e
mkdir -p "${MEDIA_ROOT:-/app/media}"
python manage.py migrate --noinput
python manage.py seed_inicial
if [ -n "$DJANGO_SUPERUSER_USERNAME" ] && [ -n "$DJANGO_SUPERUSER_PASSWORD" ]; then
  python manage.py createsuperuser --noinput 2>/dev/null && echo "Usuário administrador criado." || true
fi
# atendimento do bot do Telegram em segundo plano
python manage.py telegram_bot &
exec gunicorn config.wsgi:application --bind 0.0.0.0:3000 --workers ${WEB_WORKERS:-3} --timeout 90 --access-logfile - --forwarded-allow-ips="*"
