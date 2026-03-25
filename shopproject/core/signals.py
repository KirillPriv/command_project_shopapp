from django.db.models.signals import post_migrate
from django.dispatch import receiver

from .default_settings import DEFAULT_SITE_SETTINGS
from .models import SiteSetting


@receiver(post_migrate)
def populate_default_site_settings(sender, **kwargs):
    for key, config in DEFAULT_SITE_SETTINGS.items():
        SiteSetting.objects.get_or_create(
            key=key, defaults={"value": str(config.get("default", ""))}
        )
