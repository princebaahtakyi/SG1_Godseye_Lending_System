from pathlib import Path
import os

# -------------------------------------------------------
# BASE DIRECTORY
# -------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent.parent

# -------------------------------------------------------
# SECURITY
# -------------------------------------------------------
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "change-me-in-production")
DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"

ALLOWED_HOSTS = [
    "*",
    "localhost",
    "127.0.0.1",
]

# -------------------------------------------------------
# INSTALLED APPS
# -------------------------------------------------------
INSTALLED_APPS = [
    # Django core apps
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Project apps
    "core",
]

# -------------------------------------------------------
# MIDDLEWARE
# -------------------------------------------------------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",

    # Set timezone for the request
    "django.middleware.locale.LocaleMiddleware",

    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
]

# -------------------------------------------------------
# URLS / WSGI
# -------------------------------------------------------
ROOT_URLCONF = "django_admin.urls"
WSGI_APPLICATION = "django_admin.wsgi.application"

# -------------------------------------------------------
# DATABASE — Docker Ready
# -------------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "sg1db"),
        "USER": os.environ.get("POSTGRES_USER", "sg1"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "sg1pass"),
        "HOST": os.environ.get("POSTGRES_HOST", "postgres"),  # docker service name
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

# -------------------------------------------------------
# LANGUAGE & TIMEZONE (GHANA ACCRA)
# -------------------------------------------------------
LANGUAGE_CODE = "en-us"

# IMPORTANT — Ghana time
TIME_ZONE = "Africa/Accra"
USE_TZ = True        # Use timezone-aware timestamps
USE_I18N = True
USE_L10N = True

# -------------------------------------------------------
# TEMPLATES
# -------------------------------------------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# -------------------------------------------------------
# STATIC FILES
# -------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [
    BASE_DIR / "static",
]

# -------------------------------------------------------
# DEFAULT FIELD TYPE
# -------------------------------------------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"