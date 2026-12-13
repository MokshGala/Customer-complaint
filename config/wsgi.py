"""WSGI entry point: used by `runserver`, any WSGI server, and Vercel."""
import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()

# Vercel's Python runtime looks for a variable called `app`.
app = application
