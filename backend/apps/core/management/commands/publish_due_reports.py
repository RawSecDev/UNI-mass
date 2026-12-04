from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.core.models import ReportSchedule
from apps.core.platform_views import generate_sar_reports


class Command(BaseCommand):
    help = "Run due scheduled SAR report publications. Install in cron/celery beat."

    def handle(self, *args, **options):
        due = ReportSchedule.objects.select_related("tenant", "cycle").filter(
            status=ReportSchedule.Status.PENDING, run_at__lte=timezone.now())
        count = 0
        for job in due:
            job.status = ReportSchedule.Status.RUNNING
            job.save(update_fields=["status", "updated_at"])
            try:
                job.result = generate_sar_reports(job.tenant, job.cycle)
                job.status = ReportSchedule.Status.DONE
                job.error = ""
            except Exception as exc:  # keep the schedule inspectable rather than losing failures
                job.status = ReportSchedule.Status.FAILED
                job.error = str(exc)
            job.last_run_at = timezone.now()
            job.save()
            count += 1
        self.stdout.write(f"published {count} scheduled report run(s)")
