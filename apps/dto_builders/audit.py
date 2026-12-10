from apps.dto.audit_dto import AuditLogObject


class AuditBuilder:

    @staticmethod
    def get_audit_log_data(log) -> AuditLogObject:
        """Expects performed_by selected."""
        return AuditLogObject(
            id=str(log.pk),
            action=log.action,
            app_label=log.app_label,
            model_name=log.model_name,
            object_id=log.object_id,
            object_repr=log.object_repr,
            changes=log.changes,
            performed_by=log.performer,
            performed_by_uuid=str(log.performed_by.unique_id) if log.performed_by else None,
            ip_address=log.ip_address,
            timestamp=log.timestamp,
        )
