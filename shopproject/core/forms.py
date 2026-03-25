from django import forms

from .default_settings import DEFAULT_SITE_SETTINGS
from .models import SiteSetting


class SiteSettingForm(forms.Form):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for key, config in DEFAULT_SITE_SETTINGS.items():
            setting = SiteSetting.objects.filter(key=key).first()
            value = setting.value if setting else config.get("default")

            field_type = config.get("type")
            field_label = key.replace("_", " ").capitalize()

            if field_type == "bool":
                initial = value == "true" if isinstance(value, str) else bool(value)
                self.fields[key] = forms.BooleanField(
                    label=field_label, required=False, initial=initial
                )
            elif field_type == "int":
                self.fields[key] = forms.IntegerField(
                    label=field_label, initial=int(value)
                )
            else:
                self.fields[key] = forms.CharField(label=field_label, initial=value)


class CSVImportForm(forms.Form):
    csv_file = forms.FileField()
