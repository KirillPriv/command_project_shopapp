from django.utils.translation import gettext_lazy as _

from .common import BASE_DIR

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True
USE_TZ = True
USE_L10N = True

LANGUAGES = [
    ("en", _("English")),
    ("ru", _("Russian")),
    ("pl", _("Polish")),
]

LOCALE_PATHS = [
    BASE_DIR / "locale",
]
