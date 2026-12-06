import hashlib
import json

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel, TenantModel


class AuditEntry(TenantModel):
    """Append-only, hash-chained audit log."""

    # pinned at instantiation (default=, not auto_now_add) so the hash
    # payload's timestamp is stable across the compute→save boundary
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    action = models.CharField(max_length=60)
    entity = models.CharField(max_length=120)
    entity_id = models.CharField(max_length=64, blank=True)
    before = models.JSONField(null=True, blank=True)
    after = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    prev_hash = models.CharField(max_length=64, blank=True)
    entry_hash = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ("created_at",)

    def compute_hash(self):
        payload = json.dumps(
            {
                "actor": self.actor_id,
                "action": self.action,
                "entity": self.entity,
                "entity_id": self.entity_id,
                "after": self.after,
                "prev": self.prev_hash,
                "ts": self.created_at.isoformat() if self.created_at else "",
            },
            sort_keys=True,
            default=str,
        )
        return hashlib.sha256(payload.encode()).hexdigest()

    def save(self, *args, **kwargs):
        from django.db import connection, transaction
        # Concurrent writers must not read the same chain tip. PostgreSQL uses a
        # transaction-scoped advisory lock; SQLite tests are effectively serial.
        with transaction.atomic():
            if not self.entry_hash:
                if connection.vendor == "postgresql":
                    with connection.cursor() as cur:
                        cur.execute("SELECT pg_advisory_xact_lock(hashtext('unimass_audit_chain'))")
                last = AuditEntry.all_objects.order_by("-created_at", "-pk").first()
                self.prev_hash = last.entry_hash if last else ""
                self.entry_hash = self.compute_hash()
            super().save(*args, **kwargs)
