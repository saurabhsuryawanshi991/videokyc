"""
Django Base Settings for VideoKYC - RBI Compliant V-CIP System
"""
import os
from pathlib import Path
from datetime import timedelta
from dotenv import load_dotenv

# Check environment before loading .env
_django_env = os.environ.get('DJANGO_ENV', 'development')



# Load .env file (but environment variables already set will take precedence)
load_dotenv()

# For development, override Redis host to localhost unless explicitly set
if _django_env == 'development':

    print(f"REDIS_HOST: {os.environ.get('REDIS_HOST')}")

    if 'REDIS_HOST' not in os.environ:
        os.environ['REDIS_HOST'] = 'localhost'
    # Override REDIS_URL and CELERY URLs if they point to docker hostnames
    # if 'REDIS_URL' not in os.environ or 'redis://redis' in os.environ.get('REDIS_URL', ''):
    #     os.environ['REDIS_URL'] = 'redis://localhost:6379'
    # if 'CELERY_BROKER_URL' not in os.environ or 'redis://redis' in os.environ.get('CELERY_BROKER_URL', ''):
    #     os.environ['CELERY_BROKER_URL'] = 'redis://localhost:6379/0'
    # if 'CELERY_RESULT_BACKEND' not in os.environ or 'redis://redis' in os.environ.get('CELERY_RESULT_BACKEND', ''):
    #     os.environ['CELERY_RESULT_BACKEND'] = 'redis://localhost:6379/0'

BASE_DIR = Path(__file__).resolve().parent.parent.parent

SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', 'change-me-in-production-with-secure-key')

DEBUG = False

ALLOWED_HOSTS = ["*"]

# Application definition
DJANGO_APPS = [
    'daphne',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django_extensions'
]

THIRD_PARTY_APPS = [
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'corsheaders',
    'channels',
    'django_filters',
    'django_celery_beat',
    'django_celery_results',
]

LOCAL_APPS = [
    'users',
    'sessions',
    'verification',
    'recording',
    'transcript',
    'audit',
    'risk',
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # ✅ only once, right after security
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'audit.middleware.AuditMiddleware',
]

STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

ROOT_URLCONF = 'config.urls'

CSRF_TRUSTED_ORIGINS = [
    'https://myuat.crmnextlab.com',
]

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'
ASGI_APPLICATION = 'config.asgi.application'

# Custom User Model
AUTH_USER_MODEL = 'users.User'

# Database - SQL Server
DATABASES = {
    # 'default': {
    #     'ENGINE': 'mssql',
    #     'NAME': os.environ.get('DB_NAME', 'videokyc'),
    #     'USER': os.environ.get('DB_USER', 'sa'),
    #     'PASSWORD': os.environ.get('DB_PASSWORD', 'YourStrong@Passw0rd'),
    #     'HOST': os.environ.get('DB_HOST', 'sqlserver'),
    #     'PORT': os.environ.get('DB_PORT', '1433'),
    #     'OPTIONS': {
    #         'driver': 'ODBC Driver 18 for SQL Server',
    #         'extra_params': 'TrustServerCertificate=yes',
    #     },
    # }
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Password validation with Argon2
PASSWORD_HASHERS = [
    'django.contrib.auth.hashers.Argon2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2PasswordHasher',
    'django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher',
]

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 12}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

# Static files
STATIC_URL = '/kycvideocall/static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',          # your current files (React build copied here)
]

STATIC_ROOT = BASE_DIR / 'staticfiles' 

STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Redis Configuration - use localhost for development, redis for docker
_django_env = os.environ.get('DJANGO_ENV', 'development')
_default_redis_host = 'redis' if _django_env == 'development' else 'redis'
REDIS_HOST = os.environ.get('REDIS_HOST', _default_redis_host)
REDIS_PORT = os.environ.get('REDIS_PORT', '6379')
REDIS_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}'

raw_port = os.environ.get('REDIS_PORT', '6379')
if raw_port.startswith('tcp://'):
    REDIS_PORT = '6379'
else:
    REDIS_PORT = raw_port

# 3. Construct URL
REDIS_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}'

# Django Channels
CHANNEL_LAYERS = {
    'default': {
        # 'BACKEND': 'channels_redis.core.RedisChannelLayer',
        "BACKEND": "channels.layers.InMemoryChannelLayer",
        # 'CONFIG': {
        #     # Now int() will work because REDIS_PORT is guaranteed to be a digit string
        #     'hosts': [(REDIS_HOST, int(REDIS_PORT))],
        #     'capacity': 1500,
        #     'expiry': 10,
        # },
    },
}

# Celery Configuration
# CELERY_BROKER_URL = f'{REDIS_URL}/0'
CELERY_RESULT_BACKEND = 'django-db'
CELERY_CACHE_BACKEND = 'django-cache'
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 30 * 60
CELERY_BEAT_SCHEDULER = 'django_celery_beat.schedulers:DatabaseScheduler'

# REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_FILTER_BACKENDS': [
        'django_filters.rest_framework.DjangoFilterBackend',
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    'EXCEPTION_HANDLER': 'config.exceptions.custom_exception_handler',
}

# JWT Settings
SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=30),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'UPDATE_LAST_LOGIN': True,
    'ALGORITHM': 'HS256',
    'SIGNING_KEY': SECRET_KEY,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'AUTH_HEADER_NAME': 'HTTP_AUTHORIZATION',
    'USER_ID_FIELD': 'id',
    'USER_ID_CLAIM': 'user_id',
    'AUTH_TOKEN_CLASSES': ('rest_framework_simplejwt.tokens.AccessToken',),
    'TOKEN_TYPE_CLAIM': 'token_type',
}

DEFAULT_CORS_ORIGINS = [
    "https://127.0.0.1:3000",
    "https://localhost:3000",
    "https://192.168.1.106:3000",
    "https://127.0.0.1:8000",
    "https://192.168.1.106:9000",
    "https://10.10.12.205:9000",
    "https://10.10.12.205:3000",
]

# Read from environment variable (comma-separated) if set
_cors_env = os.environ.get("CORS_ALLOWED_ORIGINS", "")

if _cors_env == "*":
    CORS_ALLOW_ALL_ORIGINS = True
    CORS_ALLOWED_ORIGINS = []
else:
    CORS_ALLOW_ALL_ORIGINS = False
    if _cors_env:
        CORS_ALLOWED_ORIGINS = [origin.strip() for origin in _cors_env.split(",")]
    else:
        CORS_ALLOWED_ORIGINS = DEFAULT_CORS_ORIGINS

CORS_ALLOW_CREDENTIALS = True
CORS_PREFLIGHT_ACCESS_CONTROL_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept', 'accept-encoding', 'authorization', 'content-type',
    'dnt', 'origin', 'user-agent', 'x-csrftoken', 'x-requested-with',
    'x-session-token',
]

CSRF_TRUSTED_ORIGINS = [
    'https://myuat.crmnextlab.com',
    'http://localhost:8000',
    'http://127.0.0.1:8000',
]

# Security Settings
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
SESSION_COOKIE_HTTPONLY = True

# RBI V-CIP Compliance Settings
VIDEOKYC_SETTINGS = {
    'SESSION_TIMEOUT_MINUTES': 30,
    'PHRASE_EXPIRY_SECONDS': 60,
    'MIN_VIDEO_DURATION_SECONDS': 60,
    'MAX_VIDEO_DURATION_SECONDS': 1800,
    'RECORDING_RETENTION_YEARS': 10,
    'MAX_FAILED_ATTEMPTS': 3,
    'FACE_MATCH_THRESHOLD': 0.6,
    'RISK_SCORE_HIGH_THRESHOLD': 70,
    'RISK_SCORE_MEDIUM_THRESHOLD': 40,
    'SUPPORTED_ID_TYPES': ['PAN', 'AADHAAR'],
    'ENCRYPTION_KEY': os.environ.get('ENCRYPTION_KEY', 'change-me-32-byte-encryption-key!'),
}

# Ollama Settings (for OCR with vision models)
OLLAMA_BASE_URL = os.environ.get('OLLAMA_BASE_URL', 'http://localhost:11434')
OLLAMA_MODEL = os.environ.get('OLLAMA_MODEL', 'qwen2.5-vl:7b')

# DMS (Document Management System) Settings
DMS_SETTINGS = {
    'TOKEN_URL': os.environ.get('DMS_TOKEN_URL', 'https://dlp.businessbywire.com/restapidlp4/oauth2/token'),
    'API_URL': os.environ.get('DMS_API_URL', 'https://myuat.crmnextlab.com/restapidlp2/crmWebApi'),
    'USERNAME': os.environ.get('DMS_USERNAME', 'com'),
    'PASSWORD': os.environ.get('DMS_PASSWORD', '2025PIC'),
    'LAYOUT_ID': os.environ.get('DMS_LAYOUT_ID', '5008'),
    'CONFIG_ID': int(os.environ.get('DMS_CONFIG_ID', '1')),
    'OBJECT_TYPE': os.environ.get('DMS_OBJECT_TYPE', '100286'),
}

# CRM Next DMS Settings
CRM_NEXT_USERNAME = os.environ.get('CRM_NEXT_USERNAME', 'demo@acidaes.com')
CRM_NEXT_PASSWORD = os.environ.get('CRM_NEXT_PASSWORD', 'DLP@2025PIC')
CRM_NEXT_BASE_URLS = {
    'default': os.environ.get('CRM_NEXT_BASE_URL', 'https://myuat.crmnextlab.com/restapidlp2'),
    'uat': 'https://myuat.crmnextlab.com/restapidlp2',
    'prod': 'https://dlp.businessbywire.com/restapidlp4',
    'rhb': 'https://picdemo.businessbywire.com/restapi5',
}

# Face Match API Settings (External PAN Face Match Service)
FACE_MATCH_API_URL = os.environ.get('FACE_MATCH_API_URL', 'https://myuat.crmnextlab.com/picapi/PANv2_facematch_base64')
PAN_EXTRACTION_API_URL = os.environ.get('PAN_EXTRACTION_API_URL', 'https://myuat.crmnextlab.com/picapi/PANv2_base64')

# Logging Configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'json': {
            'format': '{"timestamp": "%(asctime)s", "level": "%(levelname)s", "module": "%(module)s", "message": "%(message)s"}',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'videokyc.log',
            'maxBytes': 10485760,
            'backupCount': 10,
            'formatter': 'json',
        },
        'audit_file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': BASE_DIR / 'logs' / 'audit.log',
            'maxBytes': 10485760,
            'backupCount': 50,
            'formatter': 'json',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': True,
        },
        'audit': {
            'handlers': ['console', 'audit_file'],
            'level': 'INFO',
            'propagate': False,
        },
        'videokyc': {
            'handlers': ['console', 'file'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}

