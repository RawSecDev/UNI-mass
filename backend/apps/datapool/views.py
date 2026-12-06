from django.http import FileResponse, Http404
from rest_framework import response, views

from apps.core.tenancy import get_current_tenant

from .models import ReportRun, ReportTemplate
from .tasks import execute_report_run


def _can_run(user):
    return user.roles.filter(role__in=("ADMIN", "REGISTRAR", "ORIC", "VC", "DEAN")).exists()


class ReportTemplateListView(views.APIView):
    def get(self, request):
        rows = ReportTemplate.objects.filter(active=True).order_by("code", "-version")
        return response.Response({"results": [
            {"id": str(t.pk), "code": t.code, "version": t.version, "label": t.label,
             "regulator": t.regulator, "output_kinds": t.output_kinds}
            for t in rows
        ]})


class ReportRunListView(views.APIView):
    def get(self, request):
        rows = ReportRun.objects.select_related("template", "period", "requested_by").order_by("-created_at")
        if not _can_run(request.user):
            rows = rows.filter(requested_by=request.user)
        rows = rows[:100]
        return response.Response({"results": [{
            "id": str(r.pk), "template": r.template.code, "version": r.template.version,
            "status": r.status, "artifact_sha256": r.artifact_sha256,
            "requested_by": getattr(r.requested_by, "email", ""), "created_at": r.created_at,
            "error": r.error,
        } for r in rows]})

    def post(self, request):
        if not _can_run(request.user):
            return response.Response({"detail": "You do not have report-generation authority."}, status=403)
        tenant = get_current_tenant()
        tpl = ReportTemplate.objects.filter(pk=request.data.get("template"), active=True).first()
        if not tpl:
            return response.Response({"detail": "Active report template required."}, status=400)
        period = None
        if request.data.get("period"):
            from apps.core.models import ReportingPeriod
            period = ReportingPeriod.objects.filter(pk=request.data.get("period")).first()
            if not period:
                return response.Response({"detail": "Invalid reporting period for this tenant."}, status=400)
        run = ReportRun.objects.create(
            template=tpl, period=period,
            requested_by=request.user, params=request.data.get("params") or {})
        execute_report_run.delay(str(run.pk))
        return response.Response({"id": str(run.pk), "status": run.status}, status=201)


class ReportRunDownloadView(views.APIView):
    def get(self, request, pk):
        run = ReportRun.objects.filter(pk=pk).first()
        if not run or not run.artifact:
            raise Http404
        if not (_can_run(request.user) or run.requested_by_id == request.user.id):
            return response.Response({"detail": "Not authorized."}, status=403)
        return FileResponse(run.artifact.open("rb"), as_attachment=True, filename=run.artifact.name.rsplit("/", 1)[-1])


class QualityReadinessView(views.APIView):
    """Evaluate tenant quality rules and return readiness plus current findings."""

    def get(self, request):
        if not _can_run(request.user):
            return response.Response({"detail": "You do not have data-quality access."}, status=403)
        from apps.core.tenancy import get_current_tenant
        from .quality import evaluate_quality_rules
        result = evaluate_quality_rules(get_current_tenant(), persist=True)
        result["rows"] = [{
            "rule": x["rule"].code, "severity": x["rule"].severity, "message": x["rule"].message,
            "record_model": x["record_model"], "record_id": x["record_id"], "details": x["details"],
        } for x in result["rows"][:100]]
        return response.Response(result)


class DatasetListView(views.APIView):
    def get(self, request):
        if not _can_run(request.user):
            return response.Response({"detail": "You do not have datapool access."}, status=403)
        from .imports import IMPORTERS
        from .models import Dataset
        rows = Dataset.objects.filter(active=True, base_model__in=IMPORTERS.keys()).order_by("code")
        return response.Response({"results": [
            {"id": str(x.pk), "code": x.code, "label": x.label, "base_model": x.base_model} for x in rows
        ]})


class ImportBatchView(views.APIView):
    """Upload, validate and commit reversible CSV import batches."""

    def get(self, request):
        if not _can_run(request.user):
            return response.Response({"detail": "You do not have import access."}, status=403)
        from .models import ImportBatch
        rows = ImportBatch.objects.select_related("dataset", "uploaded_by").order_by("-created_at")[:100]
        return response.Response({"results": [{
            "id": str(x.pk), "dataset": x.dataset.code, "status": x.status,
            "rows_total": x.rows_total, "rows_valid": x.rows_valid,
            "committed_count": x.committed_count, "errors": x.errors,
            "created_at": x.created_at,
        } for x in rows]})

    def post(self, request):
        if not _can_run(request.user):
            return response.Response({"detail": "You do not have import access."}, status=403)
        from .models import Dataset, ImportBatch
        dataset = Dataset.objects.filter(pk=request.data.get("dataset"), active=True).first()
        upload = request.FILES.get("file")
        if not dataset or not upload:
            return response.Response({"detail": "dataset and CSV file are required."}, status=400)
        if not upload.name.lower().endswith(".csv"):
            return response.Response({"detail": "Only CSV import files are currently supported."}, status=400)
        batch = ImportBatch.objects.create(dataset=dataset, file=upload, uploaded_by=request.user)
        return response.Response({"id": str(batch.pk), "status": batch.status}, status=201)


class ImportBatchActionView(views.APIView):
    def post(self, request, pk, action):
        if not _can_run(request.user):
            return response.Response({"detail": "You do not have import access."}, status=403)
        from .imports import commit_import_batch, validate_import_batch
        from .models import ImportBatch
        batch = ImportBatch.objects.filter(pk=pk).first()
        if not batch:
            raise Http404
        try:
            if action == "validate":
                validate_import_batch(batch)
            elif action == "commit":
                commit_import_batch(batch)
            else:
                raise Http404
        except ValueError as exc:
            return response.Response({"detail": str(exc)}, status=400)
        return response.Response({
            "id": str(batch.pk), "status": batch.status, "rows_total": batch.rows_total,
            "rows_valid": batch.rows_valid, "errors": batch.errors,
            "committed_count": batch.committed_count,
        })
