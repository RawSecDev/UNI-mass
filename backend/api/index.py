# Vercel serverless entry — exposes the Django WSGI app as `app`.
import os

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from config.wsgi import application as app  # noqa: E402
