from .base import *  # noqa

DEBUG = False
GRAPHQL_INTROSPECTION = False

# Several Gunicorn workers must share the lockout counts.
if not REDIS_URL:  # noqa: F405
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured("Set REDIS_URL in .env: production needs a shared cache.")

# Nginx terminates HTTPS and tells Django so with X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
TRUSTED_PROXY_COUNT = env.int("TRUSTED_PROXY_COUNT", default=1)  # noqa: F405

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_PRELOAD = False  # turn on only once every subdomain is on HTTPS
SECURE_REFERRER_POLICY = "same-origin"
