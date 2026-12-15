#!/bin/bash
set -euo pipefail

BACKUP_DIR="/home/marge/lab/backups"
DATE=$(date +%F_%H-%M)
FILE="$BACKUP_DIR/labdb-$DATE.sql"
KEEP_DAYS=7

mkdir -p "$BACKUP_DIR"

docker exec db1 pg_dump -U labuser -d labdb > "$FILE"

if [ ! -s "$FILE" ]; then
    echo "ERROR: backup file is empty" >&2
    rm -f "$FILE"
    exit 1
fi

find "$BACKUP_DIR" -name 'labdb-*.sql' -mtime +"$KEEP_DAYS" -delete

echo "OK: $FILE ($(du -h "$FILE" | cut -f1))"
