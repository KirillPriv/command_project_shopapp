from django.conf import settings
from django.contrib import messages
from django.contrib.auth.mixins import UserPassesTestMixin
from django.core.cache import cache
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import FormView

from .forms import SiteSettingForm
from .models import Banner, SiteSetting

BANNERS_CACHE_KEY = "active_banners"
CACHE_TTL = getattr(settings, "BANNERS_CACHE_TTL", 600)


@receiver([post_save, post_delete], sender=Banner)
def invalidate_banners_cache(sender, **kwargs):
    cache.delete(BANNERS_CACHE_KEY)


def get_banners():
    banners = cache.get(BANNERS_CACHE_KEY)

    if not banners:
        banners = list(Banner.objects.filter(is_active=True).order_by("?")[:3])
        cache.set(BANNERS_CACHE_KEY, banners, CACHE_TTL)

    return banners


def index(request):
    banners = get_banners()
    return render(request, "index.html", {"banners": banners})


class SiteSettingView(UserPassesTestMixin, FormView):
    template_name = "core/site_settings.html"
    form_class = SiteSettingForm
    success_url = reverse_lazy("core:site_settings")

    def test_func(self):
        return self.request.user.is_superuser or self.request.user.is_staff

    def form_valid(self, form):
        for key, value in form.cleaned_data.items():
            obj, _ = SiteSetting.objects.get_or_create(key=key)
            obj.value = str(value).lower() if isinstance(value, bool) else str(value)
            obj.save()

        messages.success(self.request, "Настройки успешно сохранены.")
        return super().form_valid(form)

    def post(self, request, *args, **kwargs):
        if "reset_cache" in request.POST:
            cache.clear()
            messages.success(request, "Кэш успешно сброшен.")
            return self.form_invalid(self.get_form())
        return super().post(request, *args, **kwargs)
