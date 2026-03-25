from account.models import User
from catalog.models import Category
from django import forms
from django.utils.translation import gettext_lazy as _
from product.models import Product, ProductAttribute, ProductAttributeValue

BOOLEAN_CHOICES = (
    ("", "Не учитывать"),
    ("yes", "Да"),
    ("no", "Нет"),
)


class SellerChoiceField(forms.ModelMultipleChoiceField):
    """
    Класс нужен для того чтобы после checkbox отображались у продавцов названия магазинов, а не email
    """

    def label_from_instance(self, obj):
        return obj.profile.shop_name or obj.email


class CatalogFilterForm(forms.Form):
    """
    Форма фильтрации каталога товаров.

    Позволяет фильтровать товары по следующим параметрам:
        - Название (поиск по вхождению в название и описание),
        - Бренд (множественный выбор),
        - Продавец (множественный выбор из зарегистрированных продавцов),
        - Диапазон цены (от и до).
    """

    name = forms.CharField(
        required=False,
        label=_("Name"),
        help_text=_("Search by product name or description."),
        widget=forms.TextInput(attrs={"placeholder": _("Product name")}),
    )

    in_stock = forms.BooleanField(required=False, label=_("Only in-stock products"))

    free_shipping = forms.BooleanField(required=False, label=_("With free shipping"))

    brand = forms.MultipleChoiceField(
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label=_("Brand"),
        help_text=_("Select one or more brands."),
    )

    seller = SellerChoiceField(
        queryset=User.objects.filter(profile__roles="seller"),
        required=False,
        widget=forms.CheckboxSelectMultiple,
        label=_("Seller"),
    )

    price_min = forms.DecimalField(
        required=False,
        label=_("Price from"),
        min_value=0,
        help_text=_("Minimum price."),
    )

    price_max = forms.DecimalField(
        required=False,
        label=_("Price to"),
        min_value=0,
        help_text=_("Maximum price."),
    )

    category = forms.ModelChoiceField(
        queryset=Category.objects.all(),
        required=False,
        label=_("Category"),
        help_text=_("Choose a category."),
    )

    def __init__(self, *args, **kwargs):
        """
        Конструктор формы. Динамически заполняет поле brand
        уникальными значениями брендов из базы данных. А также динамически заполняет поля с boolean значениями
        """
        super().__init__(*args, **kwargs)
        self.fields["brand"].choices = [
            (b["brand"], b["brand"])
            for b in Product.objects.values("brand").distinct()
            if b["brand"]
        ]

        bool_attr_ids = (
            ProductAttributeValue.objects.filter(value_bool__isnull=False)
            .values_list("attribute_id", flat=True)
            .distinct()
        )

        bool_attrs = ProductAttribute.objects.filter(id__in=bool_attr_ids).values(
            "id", "name", "unit"
        )

        for attr in bool_attrs:
            field_name = f"bool_attr_{attr['id']}"
            self.fields[field_name] = forms.ChoiceField(
                label=f"{attr['name']} ({attr.get('unit', '')})",
                choices=BOOLEAN_CHOICES,
                required=False,
            )
