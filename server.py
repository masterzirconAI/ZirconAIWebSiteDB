"""OVH Cloud Web WSGI entry point.

Configure the OVH Python runtime to launch this file as server.py.
The multisite document root must be the repository root (the directory
containing this file), with the public directory set to ./public.
"""
import os
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent
BACKEND_ROOT = APP_ROOT / "backend"

if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
