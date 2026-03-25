from pathlib import Path

from django.urls import reverse_lazy

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent

# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/4.2/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-4m3kp82_^@@c0%s1la(diag)w9(uk6wshk+kimu50n5et+fk%j"

ROOT_URLCONF = "shopproject.urls"

WSGI_APPLICATION = "shopproject.wsgi.application"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "account.User"

CACHE_TIME = 60 * 60 * 24  # сутки

LOGIN_REDIRECT_URL = reverse_lazy("core:index")  # перенаправляет после успешного входа
LOGIN_URL = reverse_lazy(
    "core:index"
)  # перенаправляет неавторизованного пользователя при попытке посетить закрытую страницу
LOGOUT_REDIRECT_URL = reverse_lazy("core:index")  # перенаправляет после выхода

CRISPY_TEMPLATE_PACK = "bootstrap4"
CART_SESSION_ID = "cart"

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '[{levelname}] {asctime} {name} - {message}',
            'style': '{',
            'datefmt': '%d/%b/%Y %H:%M:%S',  # это даст формат 10/Apr/2025 07:47:08
        },
    },
    'handlers': {
        'console': {  # вывод в консоль
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },

    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': False,
        },
        'django.core.mail': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'account.apps.AccountConfig': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'catalog.apps.CatalogConfig': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        # если нужно всё, что начинается с myproject
        'cart.apps.CartConfig': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'order.apps.OrderConfig': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'payment.apps.PaymentConfig': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'product.apps.ProductConfig': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'importer.apps.ImporterConfig': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}
