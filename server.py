"""OVH Cloud Web application entry point.

Configure the OVH Python runtime with:
- launch script: server.py
- public directory: public
- application environment: production

The OVH runtime provides the Python interpreter. Application dependencies are
installed into ./venv and added to sys.path before Django is imported.
"""
import os
import sys
from pathlib import Path

APP_ROOT = Path(__file__).resolve().parent
BACKEND_ROOT = APP_ROOT / "backend"
VENV_ROOT = APP_ROOT / "venv"
SITE_PACKAGES = VENV_ROOT / "lib" / f"python{sys.version_info.major}.{sys.version_info.minor}" / "site-packages"

for path in (str(BACKEND_ROOT), str(SITE_PACKAGES)):
    if path not in sys.path:
        sys.path.insert(0, path)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
