"""Environment-driven settings for local development and deployment."""

import os
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
ON_VERCEL = os.getenv("VERCEL") == "1"
DEBUG = not ON_VERCEL and os.getenv("DJANGO_DEBUG", "true").lower() == "true"
SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "local-development-only-key")
if not DEBUG and (not SECRET_KEY or SECRET_KEY == "local-development-only-key"):
    raise RuntimeError("DJANGO_SECRET_KEY must be set when DJANGO_DEBUG is false")

ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,backend").split(
        ","
    )
    if host.strip()
]
if ON_VERCEL:
    for variable in (
        "VERCEL_URL",
        "VERCEL_BRANCH_URL",
        "VERCEL_PROJECT_PRODUCTION_URL",
    ):
        host = os.getenv(variable, "").strip()
        if host and host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(host)

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "drf_spectacular",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    }
]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_ENGINE = os.getenv("DB_ENGINE") or (
    "django.db.backends.postgresql"
    if DATABASE_URL or os.getenv("DB_HOST")
    else "django.db.backends.sqlite3"
)
if ON_VERCEL and DB_ENGINE.endswith("sqlite3"):
    raise ImproperlyConfigured(
        "Configure PostgreSQL with DATABASE_URL or DB_HOST on Vercel."
    )
if DB_ENGINE.endswith("sqlite3"):
    DATABASES = {
        "default": {
            "ENGINE": DB_ENGINE,
            "NAME": os.getenv("DB_NAME", str(BASE_DIR / "local.sqlite3")),
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": DB_ENGINE,
            "NAME": os.getenv("DB_NAME", "driveweather"),
            "USER": os.getenv("DB_USER", "driveweather"),
            "PASSWORD": os.getenv("DB_PASSWORD", "driveweather-local"),
            "HOST": os.getenv("DB_HOST", "localhost"),
            "PORT": os.getenv("DB_PORT", "5432"),
            "CONN_MAX_AGE": int(os.getenv("DB_CONN_MAX_AGE", "0")),
            "DISABLE_SERVER_SIDE_CURSORS": True,
            "OPTIONS": {"connect_timeout": 5},
        }
    }
    if DATABASE_URL:
        parsed = urlsplit(DATABASE_URL)
        if parsed.scheme not in ("postgres", "postgresql") or not parsed.hostname:
            raise ImproperlyConfigured(
                "DATABASE_URL must be a PostgreSQL connection URL."
            )
        DATABASES["default"].update(
            NAME=unquote(parsed.path.lstrip("/")),
            USER=unquote(parsed.username or ""),
            PASSWORD=unquote(parsed.password or ""),
            HOST=parsed.hostname,
            PORT=str(parsed.port or 5432),
        )
        parameters = parse_qs(parsed.query)
    else:
        parameters = {}
    sslmode = os.getenv("DB_SSLMODE") or parameters.get("sslmode", [None])[0]
    if not sslmode and ON_VERCEL:
        sslmode = "require"
    if sslmode:
        DATABASES["default"]["OPTIONS"]["sslmode"] = sslmode
    # Supabase transaction pooling does not support prepared statements.
    DATABASES["default"]["OPTIONS"]["prepare_threshold"] = None

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
ORS_API_KEY = os.getenv("ORS_API_KEY", "").strip()
ORS_BASE = os.getenv("ORS_BASE", "https://api.heigit.org/openrouteservice/v2").rstrip(
    "/"
)
PHOTON_URL = os.getenv("PHOTON_URL", "https://api.heigit.org/photon/v1/api")
WEATHER_URL = os.getenv(
    "OPEN_METEO_API_BASE_URL", "https://api.open-meteo.com/v1/forecast"
)
COMMERCIAL_USE = os.getenv("COMMERCIAL_USE", "false").lower() == "true"

CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]

REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {"anon": os.getenv("API_ANON_RATE", "120/hour")},
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Drive Weather API",
    "DESCRIPTION": "Weather-aware route planning and risk analysis.",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
}
