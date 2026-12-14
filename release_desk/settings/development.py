"""
Development settings for Release Desk.
"""
from .base import *

DEBUG = True

# Development-specific installed apps
INSTALLED_APPS += [
    'django_extensions',
    'debug_toolbar',
]

MIDDLEWARE += [
    'debug_toolbar.middleware.DebugToolbarMiddleware',
]

# Debug toolbar
INTERNAL_IPS = [
    '127.0.0.1',
    'localhost',
]

# Less strict security for development
SECURE_SSL_REDIRECT = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

# Email backend for development (console)
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Disable Sentry in development
SENTRY_DSN = None

# Allow all CORS origins in development
CORS_ALLOW_ALL_ORIGINS = True

# Celery eager mode for development (run tasks synchronously)
# Comment this out if you want to test actual async behavior
# CELERY_TASK_ALWAYS_EAGER = True
# CELERY_TASK_EAGER_PROPAGATES = True
