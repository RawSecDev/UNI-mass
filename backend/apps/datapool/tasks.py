import hashlib
import io

from celery import shared_task
from django.core.files.base import ContentFile
from django.utils import timezone
from openpyxl import Workbook

from apps.core.tenancy import tenant_context

from .engine import run_template
from .models import ReportRun


@shared_task
def execute_report_run(run_id):
    run = ReportRun.all_objects.select_related("template", "tenant", "period", "requested_by").get(pk=run_id)
    run.status = "RUNNING"
    run.started_at = timezone.now()
    run.error = ""
    run.save(update_fields=["status", "started_at", "error"])
    try:
        with tenant_context(run.tenant):
            result = run_template(run.template, run.tenant, run.period)
            wb = Workbook()
            ws = wb.active
            ws.title = "Summary"
            counts = {}
            first = True
            for section in result["sections"]:
                if not first:
                    ws = wb.create_sheet(section["heading"][:31])
                first = False
                ws.append([section["heading"]])
                if section["metrics"]:
                    ws.append(["Metric", "Value"])
                    for key, value in section["metrics"].items():
                        ws.append([key, value])
                    counts[section["key"] + ".metrics"] = len(section["metrics"])
                if section["rows"]:
                    headers = list(section["rows"][0].keys())
                    ws.append(headers)
                    for row in section["rows"]:
                        ws.append([row.get(h, "") for h in headers])
                    counts[section["key"] + ".rows"] = len(section["rows"])
            out = io.BytesIO()
            wb.save(out)
            content = out.getvalue()
            run.artifact.save(f"{run.template.code}-v{run.template.version}-{run.pk}.xlsx", ContentFile(content), save=False)
            run.artifact_sha256 = hashlib.sha256(content).hexdigest()
            run.row_counts = counts
            run.data_snapshot = {"template": run.template.code, "version": run.template.version, "result": result}
            run.status = "DONE"
            run.finished_at = timezone.now()
            run.save()
            from apps.audit.services import audit_file_output
            class FakeRequest:
                user = run.requested_by
                META = {}
            audit_file_output(FakeRequest(), "REPORT_RUN_COMPLETED", "datapool.ReportRun", run.pk,
                              content, tenant=run.tenant, extra={"template": run.template.code, "version": run.template.version})
    except Exception as exc:
        run.status = "FAILED"
        run.error = str(exc)
        run.finished_at = timezone.now()
        run.save(update_fields=["status", "error", "finished_at"])
        raise
    return str(run.pk)
