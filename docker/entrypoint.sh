#!/bin/sh
set -e

echo "→ Применяем миграции..."
python manage.py migrate --noinput

echo "→ Запускаем приложение..."
exec "$@"
