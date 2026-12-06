#!/bin/sh
# Run only against an isolated development/CI project, never production.
set -eu
docker compose up -d --wait db
./scripts/migrate.sh
docker compose up -d --wait
cert=$(mktemp)
trap 'rm -f "$cert"' EXIT HUP INT TERM
docker compose cp proxy:/data/caddy/pki/authorities/local/root.crt "$cert"
curl --fail --cacert "$cert" "${SMOKE_HTTPS_URL:-https://localhost}/health/ready/"
if docker compose exec -T -e PGPASSWORD="$POSTGRES_PASSWORD" db psql -h localhost -U marisa_app -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -c 'CREATE TABLE forbidden_ddl(id int)'; then
    echo 'FAIL: application role unexpectedly has DDL' >&2
    exit 1
fi
if docker compose exec -T -e PGPASSWORD="$POSTGRES_BACKUP_PASSWORD" db psql -h localhost -U marisa_backup -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -c "INSERT INTO categories(name,is_active,description,created_at,updated_at) VALUES ('forbidden',true,'',now(),now())"; then
    echo 'FAIL: backup role unexpectedly has write access' >&2
    exit 1
fi
# Feed the host script via stdin: works with the image's COPY . . and mounted scripts.
stock_smoke() {
    docker compose run --rm -T "$@" app python manage.py shell -c \
        'exec(compile(__import__("sys").stdin.read(), "stock_smoke.py", "exec"), {"__name__": "__main__"})' \
        < ./scripts/stock_smoke.py
}
stock_smoke -e STOCK_SMOKE_SEED=1
docker compose up -d --force-recreate --wait db app
stock_smoke
docker compose exec -T backup /scripts/backup.sh
restore_db="restore_smoke_$(date -u +%Y%m%d%H%M%S)"
docker compose exec -T db createdb -U postgres "$restore_db"
docker compose exec -T -e PGUSER=postgres -e PGPASSWORD="$POSTGRES_ADMIN_PASSWORD" -e RESTORE_ISOLATED_CONFIRM=YES backup sh -c 'file=$(ls /backups/*.dump | tail -n 1); /scripts/restore.sh "$file" "$1"' sh "$restore_db"
# restore.sh intentionally omits ACLs; restore the runtime grants only in this test DB.
docker compose exec -T db psql -U postgres -d "$restore_db" -v ON_ERROR_STOP=1 <<'SQL'
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO marisa_app, marisa_backup;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO marisa_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO marisa_app;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO marisa_backup;
GRANT SELECT ON ALL SEQUENCES IN SCHEMA public TO marisa_backup;
SQL
stock_smoke -e POSTGRES_DB="$restore_db"
# Append-only fixture history and its actor must remain in this isolated project.
printf 'PASS Compose HTTPS, runtime privileges, stock restart persistence, isolated stock restore\n'
