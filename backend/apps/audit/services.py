import hashlib

from .models import AuditEntry


def log(actor, action, entity, entity_id="", before=None, after=None, ip=None, tenant=None):
    """Append one hash-chained audit entry. Called from domain actions only."""
    return AuditEntry.objects.create(
        actor=actor if getattr(actor, "is_authenticated", False) else None,
        action=action,
        entity=entity,
        entity_id=str(entity_id or ""),
        before=before,
        after=after,
        ip_address=ip,
        tenant=tenant,
    )


def audit_file_output(request, action, entity, entity_id, content, tenant=None, extra=None):
    """Audit a generated download/export with byte count and SHA-256."""
    data = bytes(content or b"")
    details = {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
    if extra:
        details.update(extra)
    return log(
        request.user, action, entity, entity_id, after=details,
        ip=request.META.get("REMOTE_ADDR"), tenant=tenant)
