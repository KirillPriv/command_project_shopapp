from django import forms
from django.contrib import admin

from .default_settings import DEFAULT_SITE_SETTINGS
from .models import Banner, SiteSetting

# Register your models here.


# Register your models here.


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    """
    Административная панель для модели Banner.

    Attributes:
        list_display (tuple): Поля, отображаемые в списке продуктов.
        list_filter (tuple): Фильтры для списка продуктов.
        search_fields (tuple): Поля, доступные для поиска.
        readonly_fields (tuple): Поля, доступные только для чтения.
    """

    list_display: tuple[str] = (
        "description",
        "product",
        "is_active",
    )
    list_filter: tuple[str] = ("is_active",)
    search_fields: tuple[str] = ("description",)


class SiteSettingForm(forms.ModelForm):
    class Meta:
        model = SiteSetting
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.key:
            config = DEFAULT_SITE_SETTINGS.get(self.instance.key, {})
            field_type = config.get("type", "str")

            if field_type == "bool":
                self.fields["value"] = forms.BooleanField(
                    label="Значение",
                    required=False,
                    initial=(
                        self.instance.value.lower() == "true"
                        if self.instance.value
                        else False
                    ),
                )
            elif field_type == "int":
                self.fields["value"] = forms.IntegerField(
                    label="Значение",
                    initial=int(self.instance.value) if self.instance.value else 0,
                )
            else:
                self.fields["value"] = forms.CharField(
                    label="Значение", initial=self.instance.value
                )


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    list_display = ("key", "value", "get_type")
    search_fields = ("key",)
    form = SiteSettingForm

    def get_type(self, obj):
        return DEFAULT_SITE_SETTINGS.get(obj.key, {}).get("type", "str")

    get_type.short_description = "Тип"
