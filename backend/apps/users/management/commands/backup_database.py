from django.core.management.base import BaseCommand

from apps.users.tasks import create_database_backup


class Command(BaseCommand):
    help = "Create a PostgreSQL backup and store it in BACKUP_S3_BUCKET or BACKUP_DIR."

    def handle(self, *args, **options):
        destination = create_database_backup()
        self.stdout.write(self.style.SUCCESS(f"Backup saved: {destination}"))
