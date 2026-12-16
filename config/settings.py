
"""Django 5.2 settings for SportShop (local + Vercel deployment)."""

import os
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv


# ============================================
# 1. DUONG DAN VA BIEN MOI TRUONG
# ============================================

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

# Nhan biet website dang chay tren Vercel
IS_HOSTED = (
    os.getenv("SPORTSHOP_HOSTED") == "1"
    or os.getenv("VERCEL") == "1"
)


# ============================================
# 2. BAO MAT VA DOMAIN
# ============================================

if IS_HOSTED:
    # Bat buoc lay khoa bi mat tu Vercel
    SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
    DEBUG = False
else:
    # Giu cau hinh phat trien tren may
    SECRET_KEY = os.getenv(
        "SECRET_KEY",
        "dev-only-change-before-deploy-this-is-not-secret",
    )
    DEBUG = os.getenv("DEBUG", "True").lower() == "true"


ALLOWED_HOSTS = [
    host.strip()
    for host in os.getenv(
        "ALLOWED_HOSTS",
        "127.0.0.1,localhost",
    ).split(",")
    if host.strip()
]

CSRF_TRUSTED_ORIGINS = []


# ============================================
# 3. CAU HINH VERCEL
# ============================================

if IS_HOSTED:

    # Lay domain cua cac ban deploy Vercel
    domain_variables = (
        "VERCEL_URL",
        "VERCEL_BRANCH_URL",
        "VERCEL_PROJECT_PRODUCTION_URL",
        "SPORTSHOP_DOMAIN",
    )

    for variable in domain_variables:
        host = os.getenv(variable, "").strip()

        if not host:
            continue

        # Chi giu ten mien, khong lay https://
        host = (
            host.removeprefix("https://")
                .removeprefix("http://")
                .split("/")[0]
        )

        if host and host not in ALLOWED_HOSTS:
            ALLOWED_HOSTS.append(host)

        origin = f"https://{host}"

        if host and origin not in CSRF_TRUSTED_ORIGINS:
            CSRF_TRUSTED_ORIGINS.append(origin)

    # Nhan biet HTTPS qua reverse proxy Vercel
    SECURE_PROXY_SSL_HEADER = (
        "HTTP_X_FORWARDED_PROTO",
        "https",
    )

    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    
    # Chi ap dung cho Vercel Production
    SECURE_SSL_REDIRECT = True

    # HSTS thu nghiem 1 gio
    SECURE_HSTS_SECONDS = 3600
    SECURE_HSTS_INCLUDE_SUBDOMAINS = False
    SECURE_HSTS_PRELOAD = False



# ============================================
# 4. CAC UNG DUNG DJANGO
# ============================================


INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    "accounts",
    "catalog.apps.CatalogConfig",
    "cart",
    "orders.apps.OrdersConfig",
    "recommender",
    "wishlist.apps.WishlistConfig",
    "reviews.apps.ReviewsConfig",
]





# ============================================
# MIDDLEWARE - SPORTSHOP
# ============================================

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

# ============================================
# 6. URL VA TEMPLATE
# ============================================

ROOT_URLCONF = "config.urls"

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
                "cart.context_processors.cart_count",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


# ============================================
# 7. CO SO DU LIEU
# ============================================

# PostgreSQL tren may tinh (giu nguyen)
if os.getenv("DATABASE_ENGINE", "postgresql") == "sqlite":

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

else:

    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "sportshop_db"),
            "USER": os.getenv("DB_USER", "sportshop_user"),
            "PASSWORD": os.getenv("DB_PASSWORD", ""),
            "HOST": os.getenv("DB_HOST", "127.0.0.1"),
            "PORT": os.getenv("DB_PORT", "5432"),
        }
    }


# Su dung Neon khi co DATABASE_URL
database_url = os.environ.get("DATABASE_URL")

if database_url:

    DATABASES["default"] = dj_database_url.parse(
        database_url,
        conn_max_age=0,
        ssl_require=True,
    )

    DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
    
    # Tai su dung ket noi PostgreSQL tren Vercel
    # CONN_MAX_AGE van bang 0 cho ASGI
    if IS_HOSTED:
        DATABASES["default"].setdefault("OPTIONS", {})["pool"] = {
            "min_size": 0,
            "max_size": 4,
            "timeout": 10,
            "max_idle": 90,
        }

elif IS_HOSTED:

    raise RuntimeError(
        "Thieu DATABASE_URL. Hay cau hinh Neon PostgreSQL "
        "trong Environment Variables cua Vercel."
    )


# ============================================
# 8. XAC THUC MAT KHAU
# ============================================

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "UserAttributeSimilarityValidator"
        )
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "MinimumLengthValidator"
        )
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "CommonPasswordValidator"
        )
    },
    {
        "NAME": (
            "django.contrib.auth.password_validation."
            "NumericPasswordValidator"
        )
    },
]


# ============================================
# 9. NGON NGU VA MUI GIO
# ============================================

LANGUAGE_CODE = "vi"

TIME_ZONE = "Asia/Ho_Chi_Minh"

USE_I18N = True
USE_TZ = True


# ============================================
# 10. STATIC FILES
# ============================================

STATIC_URL = "/static/"

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

STATIC_ROOT = BASE_DIR / "staticfiles"


# ============================================
# 11. CAC THIET LAP KHAC
# ============================================

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "catalog:home"
LOGOUT_REDIRECT_URL = "catalog:home"
