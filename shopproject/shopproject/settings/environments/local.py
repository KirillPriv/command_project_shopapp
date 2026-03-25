# settings/environments/local.py

from os import getenv

from celery.schedules import crontab

from ...settings.components.apps import *
from ...settings.components.auth import *
from ...settings.components.common import *
from ...settings.components.i18n import *
from ...settings.components.middleware import *
from ...settings.components.static import *
from ...settings.components.templates import *
from ..redis import REDIS_BASE_URL

DEBUG = True

ALLOWED_HOSTS = ["127.0.0.1", "localhost"] + getenv("DJANGO_ALLOWED_HOSTS", "").split(
    ","
)

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}
#
# CELERY_BROKER_URL = f"{REDIS_BASE_URL}/0"  # Брокер задач
# CELERY_RESULT_BACKEND = f"{REDIS_BASE_URL}/1"  # Результаты задач

# CELERY_BROKER_URL = "redis://redis:6379/0"

CELERY_BROKER_URL = 'redis://localhost:6379/0'

CELERY_BEAT_SCHEDULE = {
    "reset_view_counter_month": {
        "task": "product.tasks.reset_view_counter_each_week_or_month",
        "schedule": crontab(),
        "args": ("month",),
    },
    "reset_view_counter_week": {
        "task": "product.tasks.reset_view_counter_each_week_or_month",
        "schedule": crontab(),
        "args": ("week",),
    },
}
