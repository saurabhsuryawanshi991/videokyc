"""
Development Settings for VideoKYC
"""
import os
from .base import *
import re

DEBUG = True

DEFAULT_CORS_ORIGINS = [
    "https://127.0.0.1:3000",
    "https://192.168.1.106:3000",
    "https://127.0.0.1:8000",
    "https://192.168.1.106:9000",
    "https://10.10.12.205:9000",
    "https://10.10.12.205:3000",
]

# Read from environment variable (comma-separated) if set
_cors_env = os.environ.get("CORS_ALLOWED_ORIGINS", "")
if _cors_env:
    CORS_ALLOWED_ORIGINS = [origin.strip() for origin in _cors_env.split(",")]
else:
    CORS_ALLOWED_ORIGINS = DEFAULT_CORS_ORIGINS
# CORS for development - allow all origins
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True
CORS_PREFLIGHT_ACCESS_CONTROL_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = [
    'accept', 'accept-encoding', 'authorization', 'content-type',
    'dnt', 'origin', 'user-agent', 'x-csrftoken', 'x-requested-with',
    'x-session-token',
]

# Disable secure cookies for development
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False

LOGGING = {
    'version': 1,
    'filters': {
        'require_debug_true': {
            '()': 'django.utils.log.RequireDebugTrue',
        }
    },
    'handlers': {
        'console': {
            'level': 'DEBUG',
            'filters': ['require_debug_true'],
            'class': 'logging.StreamHandler',
        }
    },
    'loggers': {
        'django.db.backends': {
            'level': 'DEBUG',
            'handlers': ['console'],
        }
    }
}

# More permissive throttling for development
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {
    'anon': '1000/hour',
    'user': '10000/hour',
}

# Email backend for development
EMAIL_BACKEND = 'django.core.mail.backends.dummy.EmailBackend'
DEFAULT_FROM_EMAIL = 'noreply@videokyc.local'

# Frontend URL for email links
FRONTEND_URL = 'http://localhost:3000'

# Redis Configuration for local development - override any .env values
# REDIS_HOST = 'localhost'
# REDIS_PORT = '6379'
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")

REDIS_URL = f'redis://{REDIS_HOST}:{REDIS_PORT}'

# Explicitly override environment variables for local development
os.environ['REDIS_URL'] = REDIS_URL
os.environ['CELERY_BROKER_URL'] = f'{REDIS_URL}/0'
os.environ['CELERY_RESULT_BACKEND'] = f'{REDIS_URL}/0'

# Django Channels - override for localhost
match = re.match(r'tcp://(.+):(\d+)', REDIS_URL)
if match:
    REDIS_HOST = match.group(1)       # '10.43.96.212'
    REDIS_PORT = int(match.group(2))  # 6379

CHANNEL_LAYERS = {
    'default': {
        "BACKEND": "channels.layers.InMemoryChannelLayer",
        # 'BACKEND': 'channels_redis.core.RedisChannelLayer',
        # 'CONFIG': {
        #     'hosts': [(REDIS_HOST, REDIS_PORT)],
        #     'capacity': 1500,
        #     'expiry': 10,
        # },
    },
}

# Celery Configuration - override for localhost
# CELERY_BROKER_URL = f'{REDIS_URL}/0'
# CELERY_RESULT_BACKEND = f'{REDIS_URL}/0'

# Use SQLite for development (easier setup)
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Debug toolbar
INSTALLED_APPS += ['debug_toolbar']
MIDDLEWARE.insert(0, 'debug_toolbar.middleware.DebugToolbarMiddleware')
INTERNAL_IPS = ['127.0.0.1']

# Override logging for development - use console only to avoid Windows file locking issues
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {asctime} {module} - {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': True,
        },
        'audit': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'videokyc': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}

