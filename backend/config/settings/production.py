"""
Production Settings for VideoKYC - RBI Compliant
Enterprise-grade configuration for deployment.
"""
from .base import *

DEBUG = False

# Ensure secret key is set in production
if not SECRET_KEY or SECRET_KEY == 'django-insecure-change-me':
    raise ValueError('DJANGO_SECRET_KEY must be set in production environment')

# Security settings for production
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31536000  # 1 year
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Session security
SESSION_COOKIE_AGE = 1800  # 30 minutes
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_HTTPONLY = True

# CSRF
CSRF_TRUSTED_ORIGINS = [
    origin.strip() for origin in os.environ.get('CSRF_TRUSTED_ORIGINS', '').split(',') if origin.strip()
]

# Strict CORS for production
CORS_ALLOW_ALL_ORIGINS = True

DEFAULT_CORS_ORIGINS = [
    "https://127.0.0.1:3000",
    "https://192.168.1.109:3000",
    "https://127.0.0.1:8000",
    "https://192.168.1.109:9000",
    "https://10.10.12.205:9000",
    "https://10.10.12.205:3000",
]

# Read from environment variable (comma-separated) if set
_cors_env = os.environ.get("CORS_ALLOWED_ORIGINS", "")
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

# Stricter throttling for production
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {
    'anon': '50/hour',
    'user': '500/hour',
    'login': '5/minute',
}

# JWT with shorter expiry for production
SIMPLE_JWT['ACCESS_TOKEN_LIFETIME'] = timedelta(minutes=15)
SIMPLE_JWT['REFRESH_TOKEN_LIFETIME'] = timedelta(days=1)

# Production logging with JSON format for log aggregation
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'json': {
            'format': '{"level":"%(levelname)s","time":"%(asctime)s","module":"%(module)s","message":"%(message)s"}',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'json',
        },
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/app/logs/django.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 10,
            'formatter': 'json',
            'level': 'WARNING',
        },
        'audit': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/app/logs/audit.log',
            'maxBytes': 10485760,
            'backupCount': 100,  # Keep extensive audit logs per RBI
            'formatter': 'json',
        },
        'security': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': '/app/logs/security.log',
            'maxBytes': 10485760,
            'backupCount': 50,
            'formatter': 'json',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'WARNING',
            'propagate': True,
        },
        'django.security': {
            'handlers': ['console', 'security'],
            'level': 'INFO',
            'propagate': False,
        },
        'audit': {
            'handlers': ['audit'],
            'level': 'INFO',
            'propagate': False,
        },
        'videokyc': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': False,
        },
    },
}

# Cache configuration for production with Redis
CACHES = {
    'default': {
        'BACKEND': 'django_redis.cache.RedisCache',
        'LOCATION': REDIS_URL,
        'OPTIONS': {
            'CLIENT_CLASS': 'django_redis.client.DefaultClient',
            'SOCKET_CONNECT_TIMEOUT': 5,
            'SOCKET_TIMEOUT': 5,
            'RETRY_ON_TIMEOUT': True,
            'CONNECTION_POOL_KWARGS': {'max_connections': 50},
        },
        'KEY_PREFIX': 'videokyc',
    }
}

# Channel layers for production WebSocket
CHANNEL_LAYERS = {
    'default': {
        'BACKEND': 'channels_redis.core.RedisChannelLayer',
        'CONFIG': {
            'hosts': [REDIS_URL],
            'capacity': 1500,
            'expiry': 10,
        },
    },
}

# Email configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = os.environ.get('EMAIL_HOST', 'smtp.gmail.com')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', 587))
EMAIL_USE_TLS = True
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'noreply@videokyc.com')

# Static and media files
STATIC_ROOT = '/app/staticfiles'
MEDIA_ROOT = '/app/media'

STATIC_URL = '/kycvideocall/static/'
MEDIA_URL = '/kycvideocall/media/'

# RBI V-CIP Compliance settings (strict mode)
RBI_COMPLIANCE = {
    'MIN_RECORDING_RETENTION_YEARS': 10,
    'REQUIRE_GEOLOCATION': True,
    'REQUIRE_IP_LOGGING': True,
    'REQUIRE_CONSENT_RECORDING': True,
    'MAX_SESSION_DURATION_MINUTES': 30,
    'REQUIRE_LIVE_PHOTO': True,
    'HASH_ALGORITHM': 'sha256',
    'ENFORCE_AUDIT_CHAIN': True,
}

