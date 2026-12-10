"""Who is acting in this request, for code that has no request at hand (the audit signals). Set by
AuditContextMiddleware for every request and by GraphQLContext once the JWT is read; cleared when the request ends."""
import threading

_local = threading.local()


def set_current_context(user=None, ip: str = ""):
    _local.user = user
    _local.ip = ip


def set_current_user(user):
    _local.user = user


def get_current_user():
    return getattr(_local, "user", None)


def get_current_ip() -> str:
    return getattr(_local, "ip", "")


def clear_current_context():
    _local.user = None
    _local.ip = ""
