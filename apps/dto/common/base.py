import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from typing import Generic, List, Optional, TypeVar, Union

import strawberry

T = TypeVar("T")

_RESPONSES_PATH = Path(__file__).resolve().parent.parent.parent.parent / "assets" / "responses.json"


#  Base GraphQL Object ──────────────────────────────────────────────────────

@strawberry.type
class BaseObject:
    uuid: Optional[str] = None
    is_active: Optional[bool] = None
    created_at: Optional[datetime] = None


#  Standardized Response Wrapper ───────────────────────────────────────────

@lru_cache(maxsize=1)
def _response_codes() -> dict:
    with open(_RESPONSES_PATH, "r") as f:
        return {c["id"]: c for c in json.load(f)}


@strawberry.type
class ResponseObjects:
    id: str
    status: Optional[bool] = None
    code: Optional[int] = None
    message: Optional[str] = None

    @classmethod
    def get_response(cls, id: Union[int, str], message: Optional[str] = None) -> "ResponseObjects":
        code = _response_codes().get(int(id))
        if code is None:
            raise ValueError(f"Response code id={id} not found in responses.json.")
        return cls(
            id=str(code["id"]),
            status=code["status"],
            code=code["code"],
            message=message if message else code["message"],
        )


#  Pagination ───────────────────────────────────────────────────────────────

@strawberry.type
class PageObject:
    total_pages: int
    current_page: int
    items_per_page: int
    total_elements: int
    has_next: bool
    has_previous: bool


#  Generic Response Types ───────────────────────────────────────────────────

@strawberry.type
class SingleResponse(Generic[T]):
    response: ResponseObjects
    data: Optional[T] = None


@strawberry.type
class ListResponse(Generic[T]):
    response: ResponseObjects
    page: Optional[PageObject] = None
    data: List[T]


#  Base Filter Input ────────────────────────────────────────────────────────

@strawberry.input
class BaseFilteringInput:
    is_active: Optional[bool] = None
    uuid: Optional[str] = None
    search_term: Optional[str] = None
    items_per_page: Optional[int] = 20
    page_number: Optional[int] = 1
    sort_by: Optional[str] = None
    sort_direction: Optional[str] = "desc"


#  Helpers ──────────────────────────────────────────────────────────────────

MAX_ITEMS_PER_PAGE = 100


def apply_sort(queryset, filtering, allowed: Optional[dict] = None, default: Optional[str] = None):
    """Order by the sort_by the client sent, but only if it is one of the allowed keys (public key -> model field);
    anything else falls back to default."""
    sort_by = getattr(filtering, "sort_by", None) if filtering else None
    direction = (getattr(filtering, "sort_direction", None) or "desc").lower() if filtering else "desc"
    if sort_by and allowed and sort_by in allowed:
        prefix = "-" if direction == "desc" else ""
        return queryset.order_by(f"{prefix}{allowed[sort_by]}")
    if default:
        return queryset.order_by(default)
    return queryset


def build_list_response(queryset, builder_function, filtering: Optional[BaseFilteringInput] = None,
                        sort: Optional[dict] = None) -> ListResponse:
    """Paginate a queryset, build each row with builder_function(obj) and wrap it in a ListResponse."""
    from django.core.paginator import Paginator

    items_per_page = (getattr(filtering, "items_per_page", 20) or 20) if filtering else 20
    items_per_page = max(1, min(items_per_page, MAX_ITEMS_PER_PAGE))
    page_number = (getattr(filtering, "page_number", 1) or 1) if filtering else 1

    if sort:
        queryset = apply_sort(queryset, filtering, allowed=sort.get("allowed"), default=sort.get("default"))

    paginator = Paginator(queryset, items_per_page)
    page_obj = paginator.get_page(page_number)

    return ListResponse(
        response=ResponseObjects.get_response(id=1),
        page=PageObject(
            total_pages=paginator.num_pages,
            current_page=page_obj.number,
            items_per_page=items_per_page,
            total_elements=paginator.count,
            has_next=page_obj.has_next(),
            has_previous=page_obj.has_previous(),
        ),
        data=[builder_function(obj) for obj in page_obj.object_list],
    )
