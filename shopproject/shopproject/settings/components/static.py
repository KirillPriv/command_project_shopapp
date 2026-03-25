from .common import BASE_DIR

STATIC_URL = "staticfiles/"
STATICFILES_DIRS = [
    BASE_DIR / "static",  # Путь к вашей папке static в корне
]
STATIC_ROOT = BASE_DIR / "staticfiles"
