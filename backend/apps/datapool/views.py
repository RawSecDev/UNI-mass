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
