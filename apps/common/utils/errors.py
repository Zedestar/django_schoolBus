"""One way to answer an unexpected error: the user gets a generic message with a short reference, the server log gets
the full traceback under the same reference, so support can find it.

Call it inside the except block, so the traceback is logged:

    except Exception:
        return unexpected_error()
"""
import logging
import secrets
import sys

from apps.common.utils.thread_locals import get_current_user
from apps.dto.common.base import ResponseObjects, SingleResponse

UNEXPECTED_ERROR_MESSAGE = (
    "Something went wrong while processing your request. Please try again. If it keeps happening, contact the "
    "system administrator and quote reference {reference}."
)


def unexpected_error(response_cls=SingleResponse, data=None, where: str = None):
    """Log the current exception and return a generic 9003 response. Pass data=[] for a ListResponse."""
    caller = sys._getframe(1)
    where = where or caller.f_code.co_name
    reference = secrets.token_hex(3).upper()
    user = get_current_user()
    logging.getLogger(caller.f_globals.get("__name__", __name__)).exception(
        "Unexpected error ref=%s in %s (user_id=%s)", reference, where, getattr(user, "pk", None),
    )
    return response_cls(
        response=ResponseObjects.get_response(id=3, message=UNEXPECTED_ERROR_MESSAGE.format(reference=reference)),
        data=data,
    )
