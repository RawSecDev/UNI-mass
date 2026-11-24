"""Walk the audit chain in order; recompute hashes; report the first break."""
from django.core.management.base import BaseCommand

from apps.audit.models import AuditEntry


class Command(BaseCommand):
    help = "Verify the hash-chained audit log is intact. --repair re-chains."

    def add_arguments(self, parser):
        parser.add_argument("--repair", action="store_true")
        parser.add_argument("--yes", action="store_true",
                            help="required with --repair: confirms re-chaining")

    def handle(self, *args, **opts):
        entries = AuditEntry.objects.order_by("created_at", "pk").iterator()
        prev = ""
        checked = broken = 0
        for e in entries:
            checked += 1
            if e.prev_hash != prev:
                broken += 1
                self.stderr.write(
                    self.style.ERROR(
                        f"BREAK at entry {e.pk} ({e.action} {e.created_at}): "
                        f"prev_hash {e.prev_hash[:12]}… != expected {prev[:12]}…"))
                break
            expected = e.compute_hash()
            if expected != e.entry_hash:
                broken += 1
                self.stderr.write(
                    self.style.ERROR(
                        f"TAMPERED entry {e.pk}: stored {e.entry_hash[:12]}… "
                        f"!= recomputed {expected[:12]}…"))
                break
            prev = e.entry_hash
        if broken and opts["repair"]:
            if not opts["yes"]:
                self.stderr.write(self.style.ERROR(
                    "--repair re-chains the log and can mask tampering. "
                    "Confirm intent by re-running with --repair --yes."))
                raise SystemExit(2)
            self.stdout.write("Re-chaining all entries…")
            prev = ""
            for e in AuditEntry.objects.order_by("created_at", "pk"):
                e.prev_hash = prev
                e.entry_hash = e.compute_hash()
                e.save(update_fields=["prev_hash", "entry_hash"])
                prev = e.entry_hash
            # the repair itself becomes a permanent, chained audit event
            from apps.audit.services import log
            log(None, "AUDIT_REPAIR", "AuditEntry", "",
                after={"entries_rechained": checked, "new_tip": prev})
            self.stdout.write(self.style.SUCCESS(
                f"Repaired {checked} entries, tip {prev[:16]}…"))
            return
        if broken:
            raise SystemExit(1)
        self.stdout.write(self.style.SUCCESS(
            f"Chain intact — {checked} entries verified, tip {prev[:16]}…"))
