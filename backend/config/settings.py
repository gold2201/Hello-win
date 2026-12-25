"""Настройки Django. Всё окружение-зависимое читается из переменных окружения / .env."""

from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BASE_DIR.parent

env = environ.Env()
environ.Env.read_env(PROJECT_DIR / ".env")

SECRET_KEY = env("SECRET_KEY")
DEBUG = env.bool("DEBUG", default=False)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])
CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

INSTALLED_APPS = [
    "daphne",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "drf_spectacular",
    "apps.core",
    "apps.users",
    "apps.gifts",
    "apps.gift_admin",
    "apps.tasks",
    "apps.authentication",
    "apps.slot",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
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
            ],
        },
    },
]

# Если DB_HOST не задан — SQLite (удобно для локальных запусков без Postgres).
if env("DB_HOST", default=""):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("DB_NAME"),
            "USER": env("DB_USER"),
            "PASSWORD": env("DB_PASSWORD"),
            "HOST": env("DB_HOST"),
            "PORT": env("DB_PORT", default="5432"),
            "CONN_MAX_AGE": 60,
        }
    }
else:
    DATABASES = {
        "default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTH_USER_MODEL = "users.User"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "Europe/Moscow"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = PROJECT_DIR / "staticfiles"
MEDIA_URL = "/media/"
MEDIA_ROOT = PROJECT_DIR / "media"
SERVE_MEDIA = env.bool("SERVE_MEDIA", default=True)

_renderers = ["rest_framework.renderers.JSONRenderer"]
if DEBUG:
    _renderers.append("rest_framework.renderers.BrowsableAPIRenderer")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": _renderers,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_RATES": {
        "auth": env("THROTTLE_AUTH", default="30/min"),
        "spin": env("THROTTLE_SPIN", default="60/min"),
        "minigame": env("THROTTLE_MINIGAME", default="30/min"),
        # ввод ключей привязки и смена ключа (защита от перебора)
        "link": env("THROTTLE_LINK", default="10/min"),
        # публичная статистика для главной страницы
        "public": env("THROTTLE_PUBLIC", default="60/min"),
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": True,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": SECRET_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Hello Win API",
    "DESCRIPTION": "API для казино-сюрприза Hello Win",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# Для нескольких процессов замените на channels_redis.
CHANNEL_LAYERS = {"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}}

# CORS: авторизация идёт через Bearer-токен (без cookie), поэтому для ngrok-деплоя
# можно разрешить все origin, либо перечислить конкретные в CORS_ALLOWED_ORIGINS.
CORS_ALLOW_ALL_ORIGINS = env.bool("CORS_ALLOW_ALL_ORIGINS", default=DEBUG)
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])
CORS_ALLOW_HEADERS = [
    "accept",
    "authorization",
    "content-type",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
    "ngrok-skip-browser-warning",
]

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

# Игровые параметры
MINIGAME_REWARD = env.int("MINIGAME_REWARD", default=100)
MINIGAME_COOLDOWN_SECONDS = env.int("MINIGAME_COOLDOWN_SECONDS", default=30)
STARTING_BALANCE = env.int("STARTING_BALANCE", default=100)

# Экономика (см. apps/core/economy.py). Всё считается от «цены спина» — минимальной ставки.
# Слот возвращает ~95% ставок (RTP), поэтому спин «стоит» игроку в среднем 5% ставки,
# а реальные деньги в игру приходят только из старта, мини-игры и заданий.
ECONOMY_SPIN_COST = env.int("ECONOMY_SPIN_COST", default=5)
# минимум награды за задание = 5 спинов; минимум цены подарка = 30 спинов (больше стартовых
# монет, чтобы новичок не мог купить подарок сразу)
MIN_TASK_REWARD = env.int("MIN_TASK_REWARD", default=ECONOMY_SPIN_COST * 5)
MIN_GIFT_PRICE = env.int("MIN_GIFT_PRICE", default=ECONOMY_SPIN_COST * 30)
# спинов для подарка: не меньше, чем хватает на стартовый баланс на минимальных ставках (20),
# и не больше 50 — столько спинов делают ≥95% игроков, ставящих минимум на стартовые монеты
MIN_GIFT_SPINS = env.int("MIN_GIFT_SPINS", default=STARTING_BALANCE // ECONOMY_SPIN_COST)
MAX_GIFT_SPINS = env.int("MAX_GIFT_SPINS", default=50)

# Публичная лента крупных выигрышей на главной (имена скрыты: «pl***»). False — лента отключена.
PUBLIC_WINS_FEED = env.bool("PUBLIC_WINS_FEED", default=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", default="INFO")},
}
