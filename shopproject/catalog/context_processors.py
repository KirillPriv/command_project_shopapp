from pathlib import Path

from django.http import HttpRequest

from .utils import get_active_categories


def get_categories(request: HttpRequest) -> dict:
    """
    Context processor для добавления категорий во все шаблоны.
    """
    return {"categories": get_active_categories()}
