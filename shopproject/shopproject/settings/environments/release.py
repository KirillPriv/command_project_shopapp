# settings/environments/local.py

from ...settings.components.apps import *
from ...settings.components.auth import *
from ...settings.components.common import *
from ...settings.components.i18n import *
from ...settings.components.middleware import *
from ...settings.components.static import *
from ...settings.components.templates import *

DEBUG = True

ALLOWED_HOSTS = []

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
