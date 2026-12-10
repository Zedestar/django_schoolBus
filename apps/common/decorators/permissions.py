import dataclasses
import functools
import inspect
import typing
from typing import Callable, Optional

from apps.dto.common.base import ListResponse, ResponseObjects, SingleResponse


def _resolve_response_type(func: Callable):
    """The class a resolver returns (SingleResponse[X] -> SingleResponse), to answer a refusal in the same shape."""
    hint = typing.get_type_hints(func).get("return")
    origin = typing.get_origin(hint) or hint
    return origin if isinstance(origin, type) else SingleResponse


def _refusal(func: Callable, message: str, response_id: int):
    response_cls = _resolve_response_type(func)
    if response_cls is list:
        return []
    fields = {f.name for f in dataclasses.fields(response_cls)} if dataclasses.is_dataclass(response_cls) else set()
    kwargs = {"response": ResponseObjects.get_response(id=response_id, message=message)}
    if "data" in fields:
        kwargs["data"] = [] if response_cls is ListResponse else None
    if "page" in fields:
        kwargs["page"] = None
    return response_cls(**kwargs)


def login_required(permissions: Optional[list[str]] = None, roles: Optional[list[str]] = None,
                   response_message: Optional[str] = None):
    """Refuses the resolver unless someone is signed in and, when given, holds at least one of the permissions
    (core_auth Permission codes) and at least one of the roles (Role codes). Prefer permissions: roles are for the
    rare check that is about who someone is, not what they may do. Superusers pass every check. A refusal is
    answered in the resolver's own response shape."""

    def decorator(func: Callable):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            from apps.core_auth.services.permission_service import has_permission, user_role_codes

            info = kwargs.get("info")
            if info is None:
                info = args[list(inspect.signature(func).parameters).index("info")]

            user = info.context.user
            if not user or not user.is_authenticated:
                if info.context.auth_error == "Token has expired.":
                    return _refusal(func, "Session expired. Please log in again.", response_id=11)
                return _refusal(func, response_message or "Login required", response_id=0)

            if not user.is_superuser:
                if permissions and not any(has_permission(user, code) for code in permissions):
                    return _refusal(func, response_message or "You are not allowed to do this.", response_id=10)
                if roles and not set(roles) & set(user_role_codes(user)):
                    return _refusal(func, response_message or "You are not allowed to do this.", response_id=10)

            return func(*args, **kwargs)

        return wrapper

    return decorator
