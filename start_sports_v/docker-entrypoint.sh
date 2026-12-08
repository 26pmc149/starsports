#!/bin/sh
set -e

if [ -n "${DJANGO_DB_PATH}" ]; then
    mkdir -p "$(dirname "${DJANGO_DB_PATH}")"
fi

python manage.py migrate --noinput

if [ "${SEED_DATA:-false}" = "true" ] || [ "${SEED_DATA:-0}" = "1" ]; then
    python seed_data.py
fi

exec "$@"
