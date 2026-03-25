DEFAULT_SITE_SETTINGS = {
    "SITE_TITLE": {"type": "str", "default": "Мой магазин"},
    "ENABLE_CACHE": {"type": "bool", "default": True},
    "MAX_PRODUCTS_PER_PAGE": {"type": "int", "default": 20},
    "SHOW_DISCOUNTS": {"type": "bool", "default": True},
    "DEFAULT_CURRENCY": {"type": "str", "default": "₽"},
    "CACHE_TIMEOUT_24H": {"type": "int", "default": 86400},
    "BANNER_CACHE_TIMEOUT": {"type": "int", "default": 600},
    "SELLER_TOP_PRODUCTS_CACHE_TIMEOUT": {"type": "int", "default": 3600},
    "DELIVERY_STANDARD_COST": {"type": "int", "default": 200},
    "DELIVERY_EXPRESS_EXTRA_COST": {"type": "int", "default": 500},
    "DELIVERY_FREE_THRESHOLD": {"type": "int", "default": 2000},
}
