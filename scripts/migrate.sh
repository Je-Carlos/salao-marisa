#!/bin/sh
set -eu
docker compose run --rm -e POSTGRES_USER=marisa_migrator -e POSTGRES_PASSWORD="$POSTGRES_MIGRATOR_PASSWORD" app python manage.py migrate --noinput
docker compose run --rm app python manage.py collectstatic --noinput
