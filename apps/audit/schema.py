import strawberry
from django.db.models import Q

from apps.common.decorators.permissions import login_required
from apps.common.utils.errors import unexpected_error
from apps.dto.audit_dto import AuditLogFilteringInput, AuditLogObject
from apps.dto.common.base import ListResponse, build_list_response
from apps.dto_builders.audit import AuditBuilder

AUDIT_SORT = {"allowed": {"timestamp": "timestamp", "action": "action"}, "default": "-timestamp"}


@strawberry.type
class Query:

    @strawberry.field(description="Who changed what and when, newest first. Filter by objectId for one record's "
                                  "whole history, or by performedByUuid for everything one user did.")
    @login_required(permissions=["audit.view"])
    def get_audit_logs(self, info: strawberry.Info,
                       filtering: AuditLogFilteringInput | None = None) -> ListResponse[AuditLogObject]:
        try:
            from apps.audit.models import AuditLog

            logs = AuditLog.objects.select_related("performed_by")
            if filtering:
                if filtering.action:
                    logs = logs.filter(action=filtering.action.strip().upper())
                if filtering.app_label:
                    logs = logs.filter(app_label=filtering.app_label.strip())
                if filtering.model_name:
                    logs = logs.filter(model_name=filtering.model_name.strip().lower())
                if filtering.object_id:
                    logs = logs.filter(object_id=filtering.object_id.strip())
                if filtering.performed_by_uuid and filtering.performed_by_uuid.isdigit():
                    logs = logs.filter(performed_by__unique_id=int(filtering.performed_by_uuid))
                if filtering.time_from:
                    logs = logs.filter(timestamp__gte=filtering.time_from)
                if filtering.time_to:
                    logs = logs.filter(timestamp__lte=filtering.time_to)
                if filtering.search_term:
                    term = filtering.search_term.strip()
                    logs = logs.filter(Q(object_repr__icontains=term) | Q(performed_by_username__icontains=term))
            return build_list_response(logs, AuditBuilder.get_audit_log_data, filtering, sort=AUDIT_SORT)
        except Exception:
            return unexpected_error(ListResponse, data=[])
