#!/bin/sh
set -eu

python manage.py migrate --noinput

if [ "${AUTO_SEED_DATA:-false}" = "true" ]; then
    python manage.py seed_data
fi

exec "$@"
