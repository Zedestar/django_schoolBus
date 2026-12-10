from datetime import datetime
from typing import Optional

import strawberry
from strawberry.scalars import JSON

from .common.base import BaseFilteringInput


@strawberry.type
class AuditLogObject:
    id: str
    action: str
    app_label: str
    model_name: str
    object_id: str
    object_repr: str
    changes: JSON = strawberry.field(description='{"field": {"old": ..., "new": ...}}; secrets show as "(hidden)".')
    performed_by: str = strawberry.field(description='Username, or "system" when no one was signed in.')
    performed_by_uuid: Optional[str] = None
    ip_address: Optional[str] = None
    timestamp: datetime


@strawberry.input
class AuditLogFilteringInput(BaseFilteringInput):
    action: Optional[str] = None
    app_label: str | None = None
    model_name: Optional[str] = None
    object_id: Optional[str] = strawberry.field(default=None, description="The record's uuid: its whole history.")
    performed_by_uuid: Optional[str] = None
    time_from: Optional[datetime] = None
    time_to: Optional[datetime] = None
