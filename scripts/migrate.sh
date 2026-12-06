#!/bin/sh
set -eu
# Compose already reads .env, but this shell needs the migrator password too.
if [ -f .env ]; then
    set -a
    . ./.env
    set +a
fi
: "${POSTGRES_MIGRATOR_PASSWORD:?defina POSTGRES_MIGRATOR_PASSWORD no .env ou no ambiente}"
docker compose run --rm -e POSTGRES_USER=marisa_migrator -e POSTGRES_PASSWORD="$POSTGRES_MIGRATOR_PASSWORD" app python manage.py migrate --noinput
docker compose run --rm app python manage.py collectstatic --noinput
