import logging
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import quote

import boto3
from celery import shared_task
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.utils import timezone

logger = logging.getLogger(__name__)


def _database_url():
    configured = (getattr(settings, "DATABASE_URL", "") or "").strip()
    if configured:
        return configured

    database = settings.DATABASES.get("default", {})
    engine = database.get("ENGINE", "")
    if "postgresql" not in engine:
        raise ImproperlyConfigured(
            "Database backup requires DATABASE_URL or a PostgreSQL database."
        )

    user = quote(str(database.get("USER") or ""), safe="")
    password = str(database.get("PASSWORD") or "")
    auth = f"{user}:{quote(password, safe='')}@" if password else f"{user}@"
    host = database.get("HOST") or "localhost"
    port = database.get("PORT") or "5432"
    name = quote(str(database.get("NAME") or ""), safe="")
    return f"postgresql://{auth}{host}:{port}/{name}"


def _prune_local_backups(directory, retention_days):
    if retention_days <= 0:
        return 0
    cutoff = time.time() - retention_days * 86400
    removed = 0
    for path in directory.glob("zakolyuka-db-*.dump"):
        try:
            if path.stat().st_mtime < cutoff:
                path.unlink()
                removed += 1
        except OSError:
            logger.warning("Could not remove old database backup %s", path)
    return removed


def _upload_to_s3(backup_path, filename):
    bucket = settings.BACKUP_S3_BUCKET
    prefix = settings.BACKUP_S3_PREFIX.strip("/")
    key = f"{prefix}/{filename}" if prefix else filename
    client_kwargs = {}
    if settings.BACKUP_S3_ENDPOINT_URL:
        client_kwargs["endpoint_url"] = settings.BACKUP_S3_ENDPOINT_URL
    if settings.BACKUP_S3_REGION_NAME:
        client_kwargs["region_name"] = settings.BACKUP_S3_REGION_NAME
    client = boto3.client("s3", **client_kwargs)
    client.upload_file(str(backup_path), bucket, key)
    return f"s3://{bucket}/{key}"


@shared_task
def create_database_backup():
    """Create a PostgreSQL custom-format dump and store it in S3 or BACKUP_DIR."""
    backup_dir_setting = (settings.BACKUP_DIR or "").strip()
    bucket = (settings.BACKUP_S3_BUCKET or "").strip()
    if not bucket and not backup_dir_setting:
        raise ImproperlyConfigured(
            "Set BACKUP_S3_BUCKET or BACKUP_DIR to store database backups."
        )

    timestamp = timezone.now().strftime("%Y%m%dT%H%M%SZ")
    filename = f"zakolyuka-db-{timestamp}.dump"
    database_url = _database_url()

    temp_dir = None
    if backup_dir_setting:
        backup_dir = Path(backup_dir_setting)
        backup_dir.mkdir(parents=True, exist_ok=True)
    else:
        temp_dir = tempfile.TemporaryDirectory(prefix="zakolyuka-backup-")
        backup_dir = Path(temp_dir.name)
    backup_path = backup_dir / filename

    try:
        try:
            result = subprocess.run(
                [
                    "pg_dump",
                    "--format=custom",
                    "--no-owner",
                    "--no-privileges",
                    f"--file={backup_path}",
                    database_url,
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=3600,
            )
        except FileNotFoundError as error:
            raise RuntimeError(
                "pg_dump is not installed in this container."
            ) from error
        except subprocess.TimeoutExpired as error:
            raise RuntimeError("pg_dump timed out after 3600 seconds.") from error

        if result.returncode != 0:
            message = (result.stderr or "").strip()[:500]
            raise RuntimeError(f"pg_dump failed: {message or 'unknown error'}")
        if not backup_path.exists() or backup_path.stat().st_size == 0:
            raise RuntimeError("pg_dump finished without creating a backup file.")

        uploaded = None
        if bucket:
            uploaded = _upload_to_s3(backup_path, filename)
            logger.info("Database backup uploaded to %s", uploaded)
            if not settings.BACKUP_KEEP_LOCAL:
                backup_path.unlink(missing_ok=True)
        else:
            logger.info("Database backup written to %s", backup_path)

        if backup_dir_setting:
            _prune_local_backups(backup_dir, settings.BACKUP_RETENTION_DAYS)

        return uploaded or str(backup_path)
    finally:
        if temp_dir is not None:
            temp_dir.cleanup()
