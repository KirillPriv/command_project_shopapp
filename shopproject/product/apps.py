from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)


class ProductConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "product"

    def ready(self):
        logger.info("💥 ProductConfig.ready() called")
        from . import signals
