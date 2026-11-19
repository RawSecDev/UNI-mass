from .models import AuditEntry


def log(actor, action, entity, entity_id="", before=None, after=None, ip=None):
    """Append one hash-chained audit entry. Called from domain actions only."""
    return AuditEntry.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        entity=entity,
        entity_id=str(entity_id or ""),
        before=before,
        after=after,
        ip_address=ip,
    )
