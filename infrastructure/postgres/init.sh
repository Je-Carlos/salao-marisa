#!/bin/sh
set -eu
psql -v ON_ERROR_STOP=1 --username postgres --dbname "$POSTGRES_DB" -v app_password="$APP_PASSWORD" -v migrator_password="$MIGRATOR_PASSWORD" -v backup_password="$BACKUP_PASSWORD" <<'SQL'
CREATE ROLE marisa_owner NOLOGIN;
CREATE ROLE marisa_migrator LOGIN PASSWORD :'migrator_password';
GRANT marisa_owner TO marisa_migrator;
CREATE ROLE marisa_app LOGIN PASSWORD :'app_password';
CREATE ROLE marisa_backup LOGIN PASSWORD :'backup_password';
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO marisa_owner;
GRANT USAGE ON SCHEMA public TO marisa_app, marisa_backup;
ALTER DEFAULT PRIVILEGES FOR ROLE marisa_owner IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO marisa_app;
ALTER DEFAULT PRIVILEGES FOR ROLE marisa_owner IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO marisa_app;
ALTER DEFAULT PRIVILEGES FOR ROLE marisa_owner IN SCHEMA public GRANT SELECT ON TABLES TO marisa_backup;
ALTER DEFAULT PRIVILEGES FOR ROLE marisa_owner IN SCHEMA public GRANT SELECT ON SEQUENCES TO marisa_backup;
SQL
