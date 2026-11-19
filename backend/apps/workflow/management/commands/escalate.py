from django.core.management.base import BaseCommand

from apps.workflow.services import escalate_overdue


class Command(BaseCommand):
    help = "Escalate overdue workflow tasks (run from cron/Celery beat)."

    def handle(self, *args, **opts):
        n = escalate_overdue()
        self.stdout.write(self.style.SUCCESS(f"Escalated {n} overdue task(s)."))
