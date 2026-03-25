from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Profile, User


class UserAdmin(BaseUserAdmin):

    list_display = ("email", "is_staff")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        (
            "Permissions",
            {
                "fields": (
                    "is_active",
                    "is_staff",
                    "is_superuser",
                    "groups",
                    "user_permissions",
                )
            },
        ),
        ("Important dates", {"fields": ("last_login",)}),
    )

    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("email", "password1", "password2"),
            },
        ),
    )

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not hasattr(obj, "profile"):
            Profile.objects.create(user=obj, roles="customer")


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "first_name", "last_name", "get_roles")
    search_fields = ("user__email", "shop_name")

    def get_roles(self, obj):
        return obj.get_roles_display()

    get_roles.short_description = "Роли"

    def save_model(self, request, obj, form, change):
        obj.full_clean()  # запускаем clean()
        super().save_model(request, obj, form, change)


admin.site.register(User, UserAdmin)
