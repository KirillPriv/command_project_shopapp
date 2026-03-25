import os

# Общие настройки Redis для всего проекта
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
REDIS_DB = os.getenv("REDIS_DB", "0")

# Базовый URL для Redis
REDIS_BASE_URL = f"redis://{REDIS_HOST}:{REDIS_PORT}"
