import os

ENVIRONMENT = os.getenv("DJANGO_ENV", "local")

if ENVIRONMENT == "local":
    from .environments.local import *
elif ENVIRONMENT == "release":
    from .environments.release import *
else:
    raise ValueError(f"Unknown DJANGO_ENV: {ENVIRONMENT}")
