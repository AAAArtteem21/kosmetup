
from datetime import timedelta
from pathlib import Path
import os
import environ
from celery.schedules import crontab
from decouple import config
from django.core.exceptions import ImproperlyConfigured



BASE_DIR = Path(__file__).resolve().parent.parent
env = environ.Env()
env_file = Path(os.environ.get("DJANGO_ENV_FILE", BASE_DIR.parent / ".env"))
if not env_file.is_absolute():
    env_file = BASE_DIR.parent / env_file
environ.Env.read_env(env_file, overwrite=bool(os.environ.get("DJANGO_ENV_FILE")))
SECRET_KEY = config("SECRET_KEY", default="")
if not SECRET_KEY:
    raise ImproperlyConfigured("Set SECRET_KEY in the environment or .env file.")

DEBUG = config("DEBUG", default=False, cast=bool)
ALLOWED_HOSTS = [
    host.strip()
    for host in env("ALLOWED_HOSTS", default="localhost,127.0.0.1").split(",")
    if host.strip()
]
render_hostname = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "").strip()
railway_hostnames = {
    os.environ.get("RAILWAY_PUBLIC_DOMAIN", "").strip(),
    os.environ.get("RAILWAY_PRIVATE_DOMAIN", "").strip(),
}
for host in {render_hostname, *railway_hostnames}:
    if host and host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(host)


def parse_origins(value):
    return [origin.strip().rstrip("/") for origin in value.split(",") if origin.strip()]


def normalize_origin(host):
    if "://" not in host:
        return f"https://{host}"
    return host.rstrip("/")


FRONTEND_HOST = env("FRONTEND_HOST", default="").strip()
CORS_ALLOWED_ORIGINS = parse_origins(env("CORS_ALLOWED_ORIGINS", default=""))
if FRONTEND_HOST:
    frontend_origin = normalize_origin(FRONTEND_HOST)
    if frontend_origin not in CORS_ALLOWED_ORIGINS:
        CORS_ALLOWED_ORIGINS.append(frontend_origin)

CSRF_TRUSTED_ORIGINS = parse_origins(env("CSRF_TRUSTED_ORIGINS", default=""))
for host in (render_hostname, *railway_hostnames, FRONTEND_HOST):
    if host:
        trusted_origin = normalize_origin(host)
        if trusted_origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(trusted_origin)

SECURE_SSL_REDIRECT = env.bool("SECURE_SSL_REDIRECT", default=False)
SESSION_COOKIE_SECURE = SECURE_SSL_REDIRECT
CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = env.int("SECURE_HSTS_SECONDS", default=0)
SECURE_HSTS_INCLUDE_SUBDOMAINS = env.bool(
    "SECURE_HSTS_INCLUDE_SUBDOMAINS",
    default=SECURE_HSTS_SECONDS > 0,
)
SECURE_HSTS_PRELOAD = env.bool("SECURE_HSTS_PRELOAD", default=False)
is_railway = any(
    os.environ.get(name)
    for name in ("RAILWAY_ENVIRONMENT", "RAILWAY_ENVIRONMENT_ID", "RAILWAY_PROJECT_ID", "RAILWAY_SERVICE_ID")
)
if env.bool("TRUST_PROXY_SSL_HEADER", default=bool(os.environ.get("RENDER") or is_railway)):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

PUBLIC_API_DOCS = env.bool("PUBLIC_API_DOCS", default=DEBUG)
ADMIN_URL = env("ADMIN_URL", default="admin").strip("/") or "admin"


INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "apps.users",
    "apps.services",
    "apps.schedule",
    "apps.bookings",
    "apps.gift_certificates",
    "apps.notifications",
    "apps.portfolio",
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    "whitenoise.middleware.WhiteNoiseMiddleware",
    'django.contrib.sessions.middleware.SessionMiddleware',
    "corsheaders.middleware.CorsMiddleware",
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'
AUTH_USER_MODEL = "users.Client"

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": env("THROTTLE_ANON", default="120/min"),
        "user": env("THROTTLE_USER", default="1000/min"),
        "auth": env("THROTTLE_AUTH", default="20/min"),
    },
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Zakolyuka API",
    "DESCRIPTION": "API for services, schedules, bookings, and notifications.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=30),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
}

FRONTEND_URL = env("FRONTEND_URL", default="http://localhost:5173").rstrip("/")
TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN", default="")
TELEGRAM_BOT_USERNAME = env("TELEGRAM_BOT_USERNAME", default="")
EMAIL_VERIFICATION_MAX_AGE = env.int("EMAIL_VERIFICATION_MAX_AGE", default=3 * 24 * 3600)
PASSWORD_RESET_TIMEOUT = env.int("PASSWORD_RESET_TIMEOUT", default=3600)
CANCELLATION_HOURS_BEFORE = env.int("CANCELLATION_HOURS_BEFORE", default=3)
GIFT_CERTIFICATE_VALID_DAYS = env.int("GIFT_CERTIFICATE_VALID_DAYS", default=365)

STUDIO_INFO = {
    "name": env("STUDIO_NAME", default="") or "Zakolyuka",
    "address": env("STUDIO_ADDRESS", default="") or "г. Киев, ул. Примерная, 1",
    "phone": env("STUDIO_PHONE", default="") or "+380 44 000 00 00",
    "email": env("STUDIO_EMAIL", default="") or env("DEFAULT_FROM_EMAIL", default="hello@zakolyuka.com"),
    "instagram": env("STUDIO_INSTAGRAM", default="") or "https://instagram.com/zakolyuka",
    "telegram": env("STUDIO_TELEGRAM", default="") or "https://t.me/zakolyuka",
    "working_hours": env("STUDIO_WORKING_HOURS", default="") or "Пн–Сб 09:00–20:00, Вс — по записи",
    "map_url": env("STUDIO_MAP_URL", default=""),
}

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASE_URL = env("DATABASE_URL", default="")
if DATABASE_URL:
    DATABASES = {"default": env.db_url("DATABASE_URL")}
    DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=600)
    DATABASES["default"]["CONN_HEALTH_CHECKS"] = True
else:
    DATABASES = {
        "default": {
            "ENGINE": env("DB_ENGINE", default="django.db.backends.postgresql"),
            "NAME": env("DB_NAME", default="zakolyuka"),
            "USER": env("DB_USER", default="postgres"),
            "PASSWORD": env("DB_PASSWORD", default=""),
            "HOST": env("DB_HOST", default="localhost"),
            "PORT": env.int("DB_PORT", default=5432),
        }
    }


AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Europe/Kyiv'

USE_I18N = True

USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(env("MEDIA_ROOT", default=str(BASE_DIR / "media")))
SERVE_MEDIA_FILES = env.bool("SERVE_MEDIA_FILES", default=DEBUG)
AWS_S3_ENDPOINT_URL = (
    env("AWS_S3_ENDPOINT_URL", default="").strip()
    or env("AWS_ENDPOINT_URL", default="").strip()
)
if env("AWS_STORAGE_BUCKET_NAME", default=""):
    STORAGES = {
        "default": {
            "BACKEND": "storages.backends.s3.S3Storage",
            "OPTIONS": {
                "bucket_name": env("AWS_STORAGE_BUCKET_NAME"),
                "region_name": env("AWS_S3_REGION_NAME", default=""),
                "endpoint_url": AWS_S3_ENDPOINT_URL or None,
                "custom_domain": env("AWS_S3_CUSTOM_DOMAIN", default="").strip() or None,
                "default_acl": env("AWS_DEFAULT_ACL", default="public-read"),
                "querystring_auth": env.bool("AWS_QUERYSTRING_AUTH", default=False),
                "file_overwrite": False,
            },
        },
        "staticfiles": {
            "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
        },
    }
else:
    STORAGES = {
        "default": {
            "BACKEND": "django.core.files.storage.FileSystemStorage",
        },
        "staticfiles": {
            "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
        },
    }

# Weekly PostgreSQL dump, executed by the existing Celery worker via beat.
# Store copies in a private S3/R2 bucket (BACKUP_S3_BUCKET) or in a persistent
# volume mounted at BACKUP_DIR. When S3 is configured, local copies are removed
# unless BACKUP_KEEP_LOCAL=True.
BACKUP_S3_BUCKET = env("BACKUP_S3_BUCKET", default="").strip()
BACKUP_S3_PREFIX = env("BACKUP_S3_PREFIX", default="zakolyuka").strip().strip("/")
BACKUP_S3_ENDPOINT_URL = (
    env("BACKUP_S3_ENDPOINT_URL", default="").strip() or AWS_S3_ENDPOINT_URL
)
BACKUP_S3_REGION_NAME = (
    env("BACKUP_S3_REGION_NAME", default="").strip()
    or env("AWS_S3_REGION_NAME", default="").strip()
)
BACKUP_DIR = env("BACKUP_DIR", default="").strip()
BACKUP_RETENTION_DAYS = env.int("BACKUP_RETENTION_DAYS", default=56)
BACKUP_KEEP_LOCAL = env.bool("BACKUP_KEEP_LOCAL", default=False)

EMAIL_BACKEND = env(
    "EMAIL_BACKEND",
    default="django.core.mail.backends.console.EmailBackend",
)
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=25)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=False)
EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="hello@zakolyuka.com")

REDIS_URL = env("REDIS_URL", default="").strip()
if REDIS_URL:
    default_celery_broker_url = REDIS_URL
    default_celery_result_backend = REDIS_URL
else:
    REDIS_HOST = env("REDIS_HOST", default="localhost")
    REDIS_PORT = env.int("REDIS_PORT", default=6379)
    default_celery_broker_url = f"redis://{REDIS_HOST}:{REDIS_PORT}/0"
    default_celery_result_backend = f"redis://{REDIS_HOST}:{REDIS_PORT}/1"
CELERY_BROKER_URL = env(
    "CELERY_BROKER_URL",
    default=default_celery_broker_url,
)
CELERY_RESULT_BACKEND = env(
    "CELERY_RESULT_BACKEND",
    default=default_celery_result_backend,
)
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=False)
CELERY_TASK_EAGER_PROPAGATES = env.bool("CELERY_TASK_EAGER_PROPAGATES", default=False)

CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

CELERY_BEAT_SCHEDULE = {
    "create-booking-reminders-every-5-minutes": {
        "task": "apps.notifications.tasks.create_booking_reminders",
        "schedule": 300.0,
    },
    "create-weekly-database-backup": {
        "task": "apps.users.tasks.create_database_backup",
        "schedule": crontab(hour=3, minute=0, day_of_week="monday"),
    },
}

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": env("LOG_LEVEL", default="INFO"),
    },
}

SENTRY_DSN = env("SENTRY_DSN", default="").strip()
if SENTRY_DSN:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.celery import CeleryIntegration
        from sentry_sdk.integrations.django import DjangoIntegration
    except ImportError:  # pragma: no cover - optional observability dependency
        import logging

        logging.getLogger(__name__).warning("SENTRY_DSN is set but sentry-sdk is not installed.")
    else:
        sentry_sdk.init(
            dsn=SENTRY_DSN,
            environment=env("SENTRY_ENVIRONMENT", default=env("RAILWAY_ENVIRONMENT_NAME", default="production")),
            integrations=[DjangoIntegration(), CeleryIntegration()],
            traces_sample_rate=env.float("SENTRY_TRACES_SAMPLE_RATE", default=0.0),
            send_default_pii=False,
        )
