#!/bin/sh
# Run only against an isolated development/CI project, never production.
set -eu
docker compose up -d --wait db
./scripts/migrate.sh
docker compose up -d --wait
cert=$(mktemp)
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt "$cert"
curl --fail --cacert "$cert" https://localhost/health/ready/
if docker compose exec -T -e PGPASSWORD="$POSTGRES_PASSWORD" db psql -h localhost -U marisa_app -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -c 'CREATE TABLE forbidden_ddl(id int)'; then
    echo 'FAIL: application role unexpectedly has DDL' >&2
    exit 1
fi
if docker compose exec -T -e PGPASSWORD="$POSTGRES_BACKUP_PASSWORD" db psql -h localhost -U marisa_backup -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -c "INSERT INTO categories(name,is_active,description,created_at,updated_at) VALUES ('forbidden',true,'',now(),now())"; then
    echo 'FAIL: backup role unexpectedly has write access' >&2
    exit 1
fi
docker compose run --rm app python manage.py shell -c "from apps.accounts.models import User; User.objects.create_user(username='persistence_smoke')"
docker compose up -d --force-recreate --wait db app
docker compose run --rm app python manage.py shell -c "from apps.accounts.models import User; assert User.objects.filter(username='persistence_smoke').exists()"
docker compose exec -T backup /scripts/backup.sh
restore_db="restore_smoke_$(date -u +%Y%m%d%H%M%S)"
docker compose exec -T db createdb -U postgres "$restore_db"
docker compose exec -T -e PGUSER=postgres -e PGPASSWORD="$POSTGRES_ADMIN_PASSWORD" -e RESTORE_ISOLATED_CONFIRM=YES backup sh -c 'file=$(ls /backups/*.dump | tail -n 1); /scripts/restore.sh "$file" "$1"' sh "$restore_db"
docker compose exec -T db psql -U postgres -d "$restore_db" -v ON_ERROR_STOP=1 -c "SELECT 1 / count(*) FROM users WHERE username='persistence_smoke'"
# Remove only the synthetic account created above; preserve volumes and restored database.
docker compose run --rm app python manage.py shell -c "from apps.accounts.models import User; User.objects.filter(username='persistence_smoke',is_superuser=False).delete()"
printf 'PASS Compose HTTPS, runtime privileges, restart persistence, isolated restore\n'
