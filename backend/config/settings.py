from datetime import timedelta
from pathlib import Path

import environ
from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parent.parent
env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

DEBUG = env.bool("DJANGO_DEBUG", default=True)
SECRET_KEY = env("DJANGO_SECRET_KEY", default="dev-only-secret-key-change-me-in-production-0123456789")
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

INSTALLED_APPS = [
    "daphne",  # first: `runserver` serves ASGI (WebSockets) too
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # third party
    "rest_framework",
    "django_filters",
    "corsheaders",
    "drf_spectacular",
    "channels",
    # Rombo modules — order = dependency order (later apps may depend on earlier ones)
    "apps.core",
    "apps.access",
    "apps.chatter",
    "apps.references",
    "apps.company",
    "apps.pricing",
    "apps.users",
    "apps.employees",
    "apps.clients",
    "apps.projects",
    "apps.konstruktor",
    "apps.accounting",
    "apps.kassa",
    "apps.inventory",
    "apps.mrp",
    "apps.production",
    "apps.dashboard",
    "apps.crm",
    "apps.telegram",
    "apps.procurement",
    "apps.maintenance",
    "apps.specs",
    "apps.mcp",  # last: reaches every other app only through its URLs (ADR 0014)
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.chatter.tracking.ChatterMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

DATABASES = {"default": env.db("DATABASE_URL", default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}")}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "users.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
]

LANGUAGE_CODE = "uz"
TIME_ZONE = "Asia/Tashkent"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Uploaded files (drawings). Served only through authenticated API endpoints, never as public media.
MEDIA_ROOT = Path(env("MEDIA_ROOT", default=str(BASE_DIR / "media")))
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_MEMORY_SIZE = 30 * 1024 * 1024

# --- API -------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.users.authentication.VersionedJWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardPagination",
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ],
    "SEARCH_PARAM": "q",
    "ORDERING_PARAM": "sort",
    "EXCEPTION_HANDLER": "apps.core.exceptions.exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_MINUTES", default=720)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "UPDATE_LAST_LOGIN": True,
}

SPECTACULAR_SETTINGS = {"TITLE": "Rombo ERP API", "VERSION": "0.1.0", "COMPONENT_SPLIT_REQUEST": True}

CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:5173"])

SEED_ADMIN_USERNAME = env("SEED_ADMIN_USERNAME", default="admin")
SEED_ADMIN_PASSWORD = env("SEED_ADMIN_PASSWORD", default="admin12345")

# Telephony: defaults for the settings row (Telefoniya → Sozlamalar). Never commit real values.
TELEPHONY_SIP_WSS = env("TELEPHONY_SIP_WSS", default="")
TELEPHONY_SIP_DOMAIN = env("TELEPHONY_SIP_DOMAIN", default="")

# Secrets stored in the database (SIP passwords, API keys, OAuth tokens) are Fernet-encrypted with this key.
# Comma-separated for rotation (first encrypts). Empty in DEBUG → derived from SECRET_KEY (dev only).
FIELD_ENCRYPTION_KEY = env("FIELD_ENCRYPTION_KEY", default="")

# Live updates (WebSocket /ws/live/). In-memory layer = one process (dev); set REDIS_URL in production so
# the worker and the Telegram listener can publish too.
REDIS_URL = env("REDIS_URL", default="")
# Each idle socket waits in a 5 s blocking BZPOPMIN (channels_redis brpop_timeout); redis-py's default read
# timeout is also 5 s, so the client gave up just as the server answered and the consumer died. The read
# timeout must outlast the blocking read; a dead or stuck Redis still fails after it, never hangs.
CHANNEL_LAYERS = {"default": {"BACKEND": "channels_redis.core.RedisChannelLayer", "CONFIG": {"hosts": [
                      {"address": REDIS_URL, "socket_timeout": 15, "socket_connect_timeout": 5}]}}
                  if REDIS_URL else {"BACKEND": "channels.layers.InMemoryChannelLayer"}}
REALTIME_ENABLED = env.bool("REALTIME_ENABLED", default=True)

# Celery: scheduled jobs + background tasks on the same Redis (ADR 0013). No REDIS_URL (tests, dev without
# Docker) → tasks run inline and `manage.py crm_worker` runs the schedule instead of beat.
CELERY_BROKER_URL = REDIS_URL or "memory://"
CELERY_RESULT_BACKEND = None
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=not REDIS_URL)
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_TIMEZONE = TIME_ZONE
CELERY_BEAT_SCHEDULE = {
    # what crm_worker did every minute; each task expires before the next tick so a stalled worker
    # doesn't pile up runs
    "crm-stale-calls": {"task": "crm.expire_stale_calls", "schedule": 60.0, "options": {"expires": 55}},
    "crm-recordings": {"task": "crm.archive_recordings", "schedule": 60.0, "options": {"expires": 55}},
    "crm-reminders": {"task": "crm.remind_due_tasks", "schedule": 60.0, "options": {"expires": 55}},
    "crm-amocrm-tokens": {"task": "crm.refresh_amocrm_tokens", "schedule": 300.0, "options": {"expires": 290}},
    "crm-history-sync": {"task": "crm.sync_connections", "schedule": 60.0, "options": {"expires": 55}},
}
# Central Bank USD rate fetched automatically. cbu.uz doesn't answer from abroad: a server outside Uzbekistan sets
# this to false and the accountant enters the rate by hand (Hisoblar rejasi → kurslar).
CBU_RATES_AUTO = env.bool("CBU_RATES_AUTO", default=True)
if CBU_RATES_AUTO:
    # published in the morning; the evening run catches a late publication
    CELERY_BEAT_SCHEDULE |= {
        "cbu-rates-morning": {"task": "accounting.fetch_cbu_rates", "schedule": crontab(hour=9, minute=10)},
        "cbu-rates-evening": {"task": "accounting.fetch_cbu_rates", "schedule": crontab(hour=18, minute=10)},
    }

# Where outside services reach this install (webhook URLs, OAuth redirects): https://erp.rombo.uz.
# Empty → taken from the request (fine for dev; set it behind a proxy).
PUBLIC_BASE_URL = env("PUBLIC_BASE_URL", default="").rstrip("/")

# OpenSpec folder copied into the DB by `manage.py specs_sync` (Claude / Spetsifikatsiyalar read the copy)
OPENSPEC_DIR = env("OPENSPEC_DIR", default="") or str(BASE_DIR.parent / "openspec")
# Google OAuth app for call recordings in Drive (console.cloud.google.com → OAuth client, Web application;
# redirect URI = PUBLIC_BASE_URL + /api/v1/telephony/recordings/google/callback/). Empty = "ulanmagan".
GOOGLE_CLIENT_ID = env("GOOGLE_CLIENT_ID", default="")
GOOGLE_CLIENT_SECRET = env("GOOGLE_CLIENT_SECRET", default="")
# Outgoing email (purchase orders to suppliers). Empty EMAIL_HOST = "Email sozlanmagan": the send action
# refuses `via = email` with 409 and nothing else changes.
EMAIL_HOST = env("EMAIL_HOST", default="")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
EMAIL_TIMEOUT = 20
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default=EMAIL_HOST_USER or "erp@rombo.uz")
# Telegram app (my.telegram.org → API development tools). Each account may also enter its own.
TELEGRAM_API_ID = env.int("TELEGRAM_API_ID", default=0)
TELEGRAM_API_HASH = env("TELEGRAM_API_HASH", default="")

# Servis bots (apps.maintenance): BotFather tokens; webhook secret for X-Telegram-Bot-Api-Secret-Token.
# Mini Apps open at PUBLIC_BASE_URL/app/<client|master>/ (Telegram needs https); SERVICE_WEBAPP_URL overrides
# that base for a dev tunnel, e.g. https://abc.trycloudflare.com/app
SERVICE_CLIENT_BOT_TOKEN = env("SERVICE_CLIENT_BOT_TOKEN", default="")
SERVICE_MASTER_BOT_TOKEN = env("SERVICE_MASTER_BOT_TOKEN", default="")
SERVICE_WEBHOOK_SECRET = env("SERVICE_WEBHOOK_SECRET", default="")
SERVICE_WEBAPP_URL = env("SERVICE_WEBAPP_URL", default="")
# DEBUG only: the Mini App accepts "Authorization: dev <telegram id>" so it can be opened in a plain browser
SERVICE_MINIAPP_DEV = env.bool("SERVICE_MINIAPP_DEV", default=False)
