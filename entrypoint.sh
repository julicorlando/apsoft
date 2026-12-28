#!/bin/sh
set -e
mkdir -p "${MEDIA_ROOT:-/app/media}"
python manage.py migrate --noinput
python manage.py seed_inicial
python manage.py garantir_admin || echo "Aviso: não foi possível criar o administrador."
# atendimento do bot do Telegram em segundo plano
python manage.py telegram_bot &
# apaga dados vencidos (prazos da Política de Privacidade), uma vez por dia
(while true; do python manage.py limpar_cartoes || true; python manage.py limpar_apblock || true; sleep 86400; done) &
exec gunicorn config.wsgi:application --bind 0.0.0.0:3000 --workers ${WEB_WORKERS:-3} --timeout 90 --access-logfile - --forwarded-allow-ips="*"
