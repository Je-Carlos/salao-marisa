from .models import AuditLog

FORBIDDEN = {"password", "token", "secret", "cookie", "authorization", "csrfmiddlewaretoken"}


def sanitize(value):
    if isinstance(value, dict):
        return {
            str(k): sanitize(v)
            for k, v in value.items()
            if not any(s in str(k).lower() for s in FORBIDDEN)
        }
    if isinstance(value, list):
        return [sanitize(v) for v in value]
    return value


def record_event(
    *,
    actor=None,
    action,
    entity_type,
    entity_id="",
    before=None,
    after=None,
    metadata=None,
    operation=None,
):
    return AuditLog.objects.create(
        user=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        before_data=sanitize(before or {}),
        after_data=sanitize(after or {}),
        metadata=sanitize(metadata or {}),
        operation=operation,
    )
