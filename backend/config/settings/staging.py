"""
Staging Settings for VideoKYC
"""
from .production import *

DEBUG = False

# Slightly more permissive for testing
REST_FRAMEWORK['DEFAULT_THROTTLE_RATES'] = {
    'anon': '200/hour',
    'user': '2000/hour',
}

LOGGING['loggers']['videokyc']['level'] = 'DEBUG'

