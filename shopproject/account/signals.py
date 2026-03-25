from django.core.cache import cache
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Profile, User


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Автоматическое создание профиля при создании пользователя"""
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Автоматическое сохранение профиля при сохранении пользователя"""
    instance.profile.save()


@receiver(post_save, sender=Profile)
def clear_seller_cache(sender, instance, **kwargs):
    """Сбрасывает кэш при изменении профиля продавца"""
    if instance.roles == "seller":
        cache.delete(f"seller_profile_{instance.id}")
        cache.delete(f"seller_top_products_{instance.id}")
