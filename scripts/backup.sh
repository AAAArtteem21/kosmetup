#!/usr/bin/env bash
set -euo pipefail

: "${DATABASE_URL:?DATABASE_URL is required}"

BACKUP_DIR="${BACKUP_DIR:-backups}"
BACKUP_RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
DB_BACKUP="${BACKUP_DIR}/zakolyuka-db-${TIMESTAMP}.dump"
S3_BUCKET="${BACKUP_S3_BUCKET:-}"
S3_PREFIX="${BACKUP_S3_PREFIX:-zakolyuka}"

mkdir -p "${BACKUP_DIR}"
pg_dump --format=custom --no-owner --no-privileges --file="${DB_BACKUP}" "${DATABASE_URL}"
echo "Database backup written to ${DB_BACKUP}"

MEDIA_BACKUP=""
if [[ -n "${MEDIA_ROOT:-}" && -d "${MEDIA_ROOT}" ]]; then
  MEDIA_PARENT="$(dirname "${MEDIA_ROOT}")"
  MEDIA_NAME="$(basename "${MEDIA_ROOT}")"
  MEDIA_BACKUP="${BACKUP_DIR}/zakolyuka-media-${TIMESTAMP}.tar.gz"
  tar -C "${MEDIA_PARENT}" -czf "${MEDIA_BACKUP}" "${MEDIA_NAME}"
  echo "Media backup written to ${MEDIA_BACKUP}"
fi

if [[ -n "${S3_BUCKET}" ]]; then
  command -v aws >/dev/null 2>&1 || {
    echo "AWS CLI is required when BACKUP_S3_BUCKET is set" >&2
    exit 1
  }
  aws s3 cp "${DB_BACKUP}" "s3://${S3_BUCKET}/${S3_PREFIX}/$(basename "${DB_BACKUP}")"
  if [[ -n "${MEDIA_BACKUP}" ]]; then
    aws s3 cp "${MEDIA_BACKUP}" "s3://${S3_BUCKET}/${S3_PREFIX}/$(basename "${MEDIA_BACKUP}")"
  fi
  echo "Backups uploaded to s3://${S3_BUCKET}/${S3_PREFIX}/"
  # Keep local copies short-lived when an off-site copy exists.
  if [[ -z "${KEEP_LOCAL_BACKUPS:-}" ]]; then
    rm -f "${DB_BACKUP}" "${MEDIA_BACKUP}"
  fi
fi

if [[ -z "${KEEP_LOCAL_BACKUPS:-}" ]]; then
  find "${BACKUP_DIR}" -type f -name 'zakolyuka-*' -mtime +"${BACKUP_RETENTION_DAYS}" -delete
fi
