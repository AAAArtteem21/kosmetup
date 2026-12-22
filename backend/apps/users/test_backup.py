import os
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.management import call_command
from django.test import SimpleTestCase, override_settings

from .tasks import create_database_backup


def fake_pg_dump(args, **kwargs):
    file_arg = next(arg for arg in args if arg.startswith("--file="))
    Path(file_arg.removeprefix("--file=")).write_bytes(b"PGDMP backup")
    return SimpleNamespace(returncode=0, stderr="")


class DatabaseBackupTaskTests(SimpleTestCase):
    database_url = "postgresql://user:pass@postgres:5432/zakolyuka"

    def test_weekly_backup_is_registered_in_celery_beat(self):
        entry = settings.CELERY_BEAT_SCHEDULE["create-weekly-database-backup"]
        self.assertEqual(entry["task"], "apps.users.tasks.create_database_backup")
        self.assertEqual(entry["schedule"].hour, {3})
        self.assertEqual(entry["schedule"].minute, {0})
        self.assertEqual(entry["schedule"].day_of_week, {1})

    @override_settings(
        DATABASE_URL=database_url,
        BACKUP_DIR="",
        BACKUP_S3_BUCKET="backups-bucket",
        BACKUP_S3_PREFIX="/production/",
        BACKUP_S3_ENDPOINT_URL="https://r2.example.com",
        BACKUP_S3_REGION_NAME="auto",
        BACKUP_KEEP_LOCAL=False,
    )
    @patch("apps.users.tasks.boto3.client")
    @patch("apps.users.tasks.subprocess.run", side_effect=fake_pg_dump)
    def test_backup_uploads_to_s3_and_removes_temporary_file(self, run_mock, s3_client_mock):
        result = create_database_backup()

        self.assertTrue(result.startswith("s3://backups-bucket/production/zakolyuka-db-"))
        s3_client_mock.assert_called_once_with(
            "s3", endpoint_url="https://r2.example.com", region_name="auto"
        )
        local_path, bucket, key = s3_client_mock.return_value.upload_file.call_args.args
        self.assertEqual(bucket, "backups-bucket")
        self.assertEqual(key, f"production/{Path(local_path).name}")
        self.assertFalse(Path(local_path).exists())

        args = run_mock.call_args.args[0]
        self.assertEqual(
            args[:4],
            ["pg_dump", "--format=custom", "--no-owner", "--no-privileges"],
        )
        self.assertEqual(args[-1], self.database_url)
        self.assertEqual(run_mock.call_args.kwargs["timeout"], 3600)

    @override_settings(
        DATABASE_URL=database_url,
        BACKUP_DIR="",
        BACKUP_S3_BUCKET="",
        BACKUP_S3_ENDPOINT_URL="",
        BACKUP_S3_REGION_NAME="",
    )
    def test_backup_requires_storage_configuration(self):
        with self.assertRaisesMessage(ImproperlyConfigured, "BACKUP_S3_BUCKET or BACKUP_DIR"):
            create_database_backup()

    def test_backup_requires_postgresql_when_database_url_is_missing(self):
        with self.settings(
            DATABASE_URL="",
            BACKUP_S3_BUCKET="",
            BACKUP_DIR=tempfile.gettempdir(),
            DATABASES={
                "default": {
                    "ENGINE": "django.db.backends.sqlite3",
                    "NAME": "db.sqlite3",
                }
            },
        ):
            with self.assertRaisesMessage(ImproperlyConfigured, "requires DATABASE_URL"):
                create_database_backup()

    @override_settings(DATABASE_URL=database_url, BACKUP_S3_BUCKET="", BACKUP_DIR="")
    @patch("apps.users.tasks.subprocess.run")
    def test_backup_builds_postgresql_url_from_db_settings(self, run_mock):
        run_mock.side_effect = fake_pg_dump
        databases = {
            "default": {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": "zakolyuka",
                "USER": "studio user",
                "PASSWORD": "p@ss/word",
                "HOST": "db",
                "PORT": 5432,
            }
        }
        with tempfile.TemporaryDirectory() as directory:
            with self.settings(
                DATABASE_URL="", DATABASES=databases, BACKUP_DIR=directory
            ):
                create_database_backup()

        self.assertEqual(
            run_mock.call_args.args[0][-1],
            "postgresql://studio%20user:p%40ss%2Fword@db:5432/zakolyuka",
        )

    @override_settings(
        DATABASE_URL=database_url,
        BACKUP_S3_BUCKET="",
        BACKUP_RETENTION_DAYS=5,
    )
    @patch("apps.users.tasks.subprocess.run", side_effect=fake_pg_dump)
    def test_backup_keeps_local_dumps_and_prunes_expired_ones(self, run_mock):
        with tempfile.TemporaryDirectory() as directory:
            old_backup = Path(directory) / "zakolyuka-db-20200101T000000Z.dump"
            old_backup.write_bytes(b"old")
            old_time = time.time() - 10 * 86400
            os.utime(old_backup, (old_time, old_time))
            with self.settings(BACKUP_DIR=directory):
                result = create_database_backup()

            self.assertTrue(Path(result).exists())
            self.assertEqual(Path(result).parent, Path(directory))
            self.assertFalse(old_backup.exists())
            self.assertTrue(Path(result).name.startswith("zakolyuka-db-"))

    @override_settings(
        DATABASE_URL=database_url,
        BACKUP_S3_BUCKET="",
        BACKUP_DIR="",
    )
    @patch("apps.users.tasks.subprocess.run")
    def test_backup_reports_pg_dump_failure(self, run_mock):
        run_mock.return_value = SimpleNamespace(
            returncode=1, stderr="connection refused"
        )
        with tempfile.TemporaryDirectory() as directory:
            with self.settings(BACKUP_DIR=directory):
                with self.assertRaisesMessage(RuntimeError, "pg_dump failed: connection refused"):
                    create_database_backup()

    @patch("apps.users.tasks.subprocess.run", side_effect=fake_pg_dump)
    @override_settings(DATABASE_URL=database_url, BACKUP_S3_BUCKET="", BACKUP_DIR="")
    def test_management_command_runs_backup(self, run_mock):
        from io import StringIO

        with tempfile.TemporaryDirectory() as directory:
            with self.settings(BACKUP_DIR=directory):
                output = StringIO()
                call_command("backup_database", stdout=output)

        self.assertIn("Backup saved:", output.getvalue())
