from django import template

register = template.Library()


@register.filter
def get_item(obj, key):
    """
    Кастомный шаблонный фильтр Django для получения элемента по ключу из объекта,
    поддерживающего доступ через квадратные скобки (например, формы или словари).

    Пример использования в шаблоне:
        {{filter_form|get_item:"field_name"}}

    Это позволяет безопасно извлекать поле формы по его имени, заданному динамически.

    :param obj: Объект, из которого нужно получить значение (например, форма Django).
    :param key: Ключ, по которому нужно получить элемент.
    :return: Значение по ключу, либо пустая строка '' в случае ошибки.
    """
    try:
        return obj[key]
    except (KeyError, TypeError, AttributeError):
        return ""
