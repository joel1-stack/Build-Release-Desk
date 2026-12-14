"""
ASGI config for Release Desk.

It exposes the ASGI callable as a module-level variable named ``application``.
"""

import os

from django.core.asgi import get_asgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'release_desk.settings.production')

application = get_asgi_application()
