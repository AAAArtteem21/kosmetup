#!/usr/bin/env bash
set -euo pipefail

: "${DATABASE_URL:?DATABASE_URL is required}"

if [[ "${1:-}" != "--confirm" ]]; then
  echo "Usage: DATABASE_URL=... $0 --confirm path/to/zakolyuka-db-*.dump" >&2
  echo "This replaces objects in the target database. Create a fresh backup first." >&2
  exit 1
fi

BACKUP_FILE="${2:-}"
if [[ -z "${BACKUP_FILE}" || ! -f "${BACKUP_FILE}" ]]; then
  echo "Backup file not found: ${BACKUP_FILE:-<missing>}" >&2
  exit 1
fi

pg_restore \
  --clean \
  --if-exists \
  --no-owner \
  --no-privileges \
  --single-transaction \
  --dbname="${DATABASE_URL}" \
  "${BACKUP_FILE}"

echo "Database restored from ${BACKUP_FILE}"
if [[ -n "${MEDIA_ROOT:-}" ]]; then
  echo "If you also have a media tar.gz backup, restore it with: tar -C \"$(dirname "${MEDIA_ROOT}")\" -xzf <archive>"
fi
