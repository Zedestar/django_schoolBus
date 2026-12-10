from django.contrib.auth import get_user_model

from .jwt_service import JWTService

User = get_user_model()


def get_request_user(request):
    """The user of an "Authorization: Bearer <access token>" header, or None without one. ValueError when the
    token is expired or invalid, or its user is gone or inactive."""
    header = request.META.get("HTTP_AUTHORIZATION", "")
    if not header.startswith(("Bearer ", "JWT ")):
        return None
    token = header.split(" ", 1)[1].strip()
    if not token:
        return None

    payload = JWTService.decode(token)
    user = User.objects.filter(pk=payload.get("user_id"), is_active=True).first()
    if user is None:
        raise ValueError("User not found or inactive.")
    return user
