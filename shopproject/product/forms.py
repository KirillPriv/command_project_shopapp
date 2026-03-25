from catalog.models import Category
from django import forms
from django.db.models import Q
from django.utils.translation import gettext_lazy as _

from .models import Product, ProductPrice, Review


class ReviewForm(forms.ModelForm):
    """
    Форма отзыва с выбором продавца (ProductPrice), ограниченным выбранным товаром (Product).
    """

    class Meta:
        model = Review
        fields = ["text", "rating", "product_price"]
        widgets = {
            "text": forms.Textarea(
                attrs={"class": "form-textarea", "placeholder": _("Review")}
            ),
            "rating": forms.NumberInput(
                attrs={
                    "min": 1,
                    "max": 5,
                    "class": "form-input",
                    "placeholder": _("Rating (1–5)"),
                }
            ),
            "product_price": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, product=None, **kwargs):
        super().__init__(*args, **kwargs)
        if product:
            # Ограничиваем список продавцов только теми, у кого есть этот товар
            self.fields["product_price"].queryset = ProductPrice.objects.filter(
                product=product
            )


class ProductPriceForm(forms.ModelForm):
    """Форма для создания новой записи в ProductPrice"""

    new_product_name = forms.CharField(
        label="Название нового товара",
        required=False,
        help_text=_("Fill in only if the product is not in the database"),
    )
    new_product_description = forms.CharField(
        label=_("Description"), widget=forms.Textarea, required=False
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.all(), label=_("Category"), required=False
    )
    new_product_brand = forms.CharField(label=_("Brand"), required=False)
    new_product_image = forms.ImageField(label=_("Image"), required=False)

    class Meta:
        model = ProductPrice
        fields = ["product", "price", "stock"]
        widgets = {
            "product": forms.Select(attrs={"class": "product-selector"}),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.fields["product"].required = False
        self.fields["product"].empty_label = _("--- Create new product ---")

        if self.user and self.user.is_authenticated:
            existing_products = ProductPrice.objects.filter(
                seller=self.user
            ).values_list("product", flat=True)

            self.fields["product"].queryset = Product.objects.exclude(
                Q(pk__in=existing_products) | Q(is_active=False)
            )

    def clean(self):
        cleaned_data = super().clean()
        product = cleaned_data.get("product")
        new_product_name = cleaned_data.get("new_product_name")

        if not product and not new_product_name:
            raise forms.ValidationError(
                _("Select an existing product or provide data for a new one.")
            )
        if product and new_product_name:
            raise forms.ValidationError(
                _(
                    "You cannot select an existing product and create a new one at the same time."
                )
            )

        return cleaned_data
