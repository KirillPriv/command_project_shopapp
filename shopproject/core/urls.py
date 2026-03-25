from django.urls import path

from .views import SiteSettingView, index

app_name = "core"

urlpatterns = [
    path("index/", index, name="index"),
    path("settings/", SiteSettingView.as_view(), name="site_settings"),
]
