import logging
from dataclasses import dataclass
from typing import Any, Optional

from django.conf import settings
from django.http import HttpRequest, HttpResponse
from strawberry.django.views import GraphQLView

logger = logging.getLogger(__name__)


@dataclass
class GraphQLContext:
    request: HttpRequest
    response: HttpResponse
    user: Optional[Any] = None
    ip_address: str = ""
    auth_error: Optional[str] = None

    @classmethod
    def build(cls, request: HttpRequest, response: HttpResponse) -> "GraphQLContext":
        from apps.core_auth.services.auth_context import get_request_user
        from apps.common.utils.thread_locals import set_current_user
        from apps.common.utils.utils import get_client_ip

        ctx = cls(request=request, response=response, ip_address=get_client_ip(request))
        try:
            ctx.user = get_request_user(request)
        except ValueError as exc:
            ctx.auth_error = str(exc)
            logger.debug("Auth context build failed: %s", exc)
        # The audit signals read the acting user from here: without this every API change would be "anonymous".
        set_current_user(ctx.user)
        return ctx


class CustomGraphQLView(GraphQLView):
    def get_context(self, request: HttpRequest, response: HttpResponse) -> GraphQLContext:
        return GraphQLContext.build(request, response)

    def process_result(self, request: HttpRequest, result):
        # Outside DEBUG, drop "Did you mean ...?" hints: they reveal the schema's field names.
        if not settings.DEBUG and result.errors:
            cleaned = []
            for err in result.errors:
                msg = str(err.message)
                if "Did you mean" in msg:
                    msg = msg.split("Did you mean")[0].strip()
                cleaned.append(type(err)(message=msg, nodes=err.nodes, source=err.source, positions=err.positions,
                                         path=err.path, original_error=err.original_error,
                                         extensions=err.extensions))
            result = type(result)(data=result.data, errors=cleaned, extensions=result.extensions)
        return super().process_result(request, result)

    def should_render_graphql_ide(self, request: HttpRequest) -> bool:
        return settings.DEBUG and super().should_render_graphql_ide(request)
