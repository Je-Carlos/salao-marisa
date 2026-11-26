#!/bin/sh
set -eu
umask 077
stamp=$(date -u +%Y%m%dT%H%M%SZ)
file="/backups/$stamp.dump"
pg_dump --format=custom --file="$file.partial"
pg_restore --list "$file.partial" >/dev/null
mv "$file.partial" "$file"
sha256sum "$file" >"$file.sha256"
find /backups -type f -mtime +30 -name '*.dump*' -delete
printf '%s Backup local concluído; cópia externa não configurada\n' "$stamp"
