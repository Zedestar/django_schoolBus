from .utils.thread_locals import clear_current_context, set_current_context
from .utils.utils import get_client_ip


class AuditContextMiddleware:
    """Records the acting user and IP for the audit signals at the start of every request, and forgets them at the
    end. request.user is only set for admin (session) logins; API requests carry a JWT, which GraphQLContext reads
    and then records with set_current_user."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        set_current_context(user=user if user is not None and user.is_authenticated else None,
                            ip=get_client_ip(request))
        try:
            return self.get_response(request)
        finally:
            clear_current_context()
