#!/bin/sh
set -eu
if [ "$#" -ne 2 ] || [ "${RESTORE_ISOLATED_CONFIRM:-}" != YES ]; then
    echo 'Uso: RESTORE_ISOLATED_CONFIRM=YES restore.sh arquivo.dump banco_teste_existente_vazio' >&2
    exit 2
fi
case "$2" in test_*|restore_*) ;; *) echo 'Destino deve começar com test_ ou restore_' >&2; exit 2;; esac
sha256sum -c "$1.sha256"
pg_restore --exit-on-error --no-owner --no-privileges --dbname="$2" "$1"
