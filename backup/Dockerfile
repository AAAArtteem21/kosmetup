FROM postgres:17-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends awscli ca-certificates gzip tar \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY scripts/backup.sh /app/scripts/backup.sh

# Railway Cron runs this image once per schedule. Mount a volume at /backups
# or set BACKUP_S3_BUCKET/AWS credentials to keep copies off the container.
ENV BACKUP_DIR=/backups \
    BACKUP_RETENTION_DAYS=56

RUN chmod 755 /app/scripts/backup.sh \
    && mkdir -p /backups \
    && chmod 700 /backups

CMD ["/app/scripts/backup.sh"]
