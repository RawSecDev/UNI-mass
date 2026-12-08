"""Platform-owner API — Tier 1 of the SaaS structure (multi-reports.md §6.1).

Only tenant-less PLATFORM_ADMINs cross the tenant boundary here: every
query deliberately uses `all_objects` / tenant-explicit filtering.
"""
import secrets

from django.contrib.auth import get_user_model
from django.db.models import Count
from rest_framework import status, views
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import Role, Scope, UserRole
from apps.accounts.permissions import is_platform_admin
from apps.core.models import Tenant

User = get_user_model()

RECORD_MODELS = None  # lazy — populated per request to avoid app-loading cycles


def _is_platform_admin(user):
    return is_platform_admin(user)


def _tenant_stats(tenant):
    from apps.oric import models as oric_models
    from apps.people.models import Employee

    record_models = [
        oric_models.Publication, oric_models.ResearchGrant, oric_models.Patent,
        oric_models.Supervision, oric_models.OutreachActivity, oric_models.Award,
        oric_models.CourseFile, oric_models.CourseCLO,
    ]
    records = sum(m.all_objects.filter(tenant=tenant).count() for m in record_models)
    verified = sum(
        m.all_objects.filter(tenant=tenant, status="VERIFIED").count() for m in record_models
    )
    return {
        "users": User.objects.filter(tenant=tenant).count(),
        "employees": Employee.all_objects.filter(tenant=tenant).count(),
        "records": records,
        "verified_records": verified,
    }


def _serialize(tenant, with_stats=False):
    data = {
        "id": str(tenant.id), "name": tenant.name, "code": tenant.code,
        "status": tenant.status, "plan": tenant.plan,
        "subscription_expires": tenant.subscription_expires,
        "contact_email": tenant.contact_email, "is_active": tenant.is_active,
        "created_at": tenant.created_at,
    }
    if with_stats:
        data["stats"] = _tenant_stats(tenant)
    return data


class TenantListCreateView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        tenants = Tenant.objects.all().order_by("name")
        return Response({"results": [_serialize(t, with_stats=True) for t in tenants]})

    def post(self, request):
        """Provision a university: tenant row + first university-admin login."""
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        d = request.data
        name = (d.get("name") or "").strip()
        code = (d.get("code") or "").strip().lower()
        admin_email = (d.get("admin_email") or "").strip().lower()
        admin_name = (d.get("admin_name") or "").strip()
        if not name or not code or not admin_email:
            return Response(
                {"detail": "name, code and admin_email are required."}, status=400)
        if Tenant.objects.filter(code=code).exists():
            return Response({"detail": "Tenant code already taken."}, status=400)
        if User.objects.filter(email=admin_email).exists():
            return Response({"detail": "Admin email already registered."}, status=400)

        tenant = Tenant.objects.create(
            name=name, code=code,
            contact_email=d.get("contact_email") or admin_email,
            plan=d.get("plan", "trial"), status=d.get("status", "TRIAL"),
        )
        password = secrets.token_urlsafe(10)
        username = admin_email.split("@")[0] + "." + code
        base, n = username, 1
        while User.objects.filter(username=username).exists():
            n += 1
            username = f"{base}{n}"
        admin = User.objects.create_user(username, admin_email, password)
        admin.first_name = admin_name
        admin.tenant = tenant
        admin.save()
        UserRole.objects.create(user=admin, role=Role.ADMIN, scope=Scope.UNIVERSITY, tenant=tenant)
        UserRole.objects.create(user=admin, role=Role.REGISTRAR, scope=Scope.UNIVERSITY, tenant=tenant)

        out = _serialize(tenant)
        # credentials are returned exactly once — the platform owner hands them over
        out["admin_credentials"] = {"username": username, "email": admin_email, "password": password}
        return Response(out, status=status.HTTP_201_CREATED)


class TenantDetailView(views.APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        tenant = Tenant.objects.filter(pk=pk).first()
        if not tenant:
            return Response({"detail": "Not found."}, status=404)
        for field in ("name", "status", "plan", "subscription_expires", "contact_email", "is_active"):
            if field in request.data:
                setattr(tenant, field, request.data[field])
        tenant.save()
        return Response(_serialize(tenant, with_stats=True))

    def get(self, request, pk):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        tenant = Tenant.objects.filter(pk=pk).first()
        if not tenant:
            return Response({"detail": "Not found."}, status=404)
        return Response(_serialize(tenant, with_stats=True))


# ---------- Quote requests (sales pipeline) ----------

class QuoteSubmitView(views.APIView):
    """PUBLIC endpoint — the landing page's only conversion action."""
    permission_classes = []
    authentication_classes = []

    def post(self, request):
        d = request.data
        from apps.core.models import QuoteRequest
        uni = (d.get("university_name") or "").strip()
        name = (d.get("contact_name") or "").strip()
        email = (d.get("email") or "").strip().lower()
        if not uni or not name or not email or "@" not in email:
            return Response({"detail": "university_name, contact_name and a valid email are required."}, status=400)
        QuoteRequest.objects.create(
            university_name=uni, contact_name=name, email=email,
            phone=(d.get("phone") or "")[:40], message=(d.get("message") or "")[:4000],
            faculty_count=d.get("faculty_count") or None,
        )
        return Response({"detail": "Request received — we will contact you shortly."}, status=201)


class QuoteListView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.core.models import QuoteRequest
        rows = QuoteRequest.objects.all().order_by("-created_at")[:200]
        return Response({"results": [{
            "id": str(q.id), "university_name": q.university_name, "contact_name": q.contact_name,
            "email": q.email, "phone": q.phone, "faculty_count": q.faculty_count,
            "message": q.message, "status": q.status, "notes": q.notes, "created_at": q.created_at,
        } for q in rows]})


class QuoteDetailView(views.APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.core.models import QuoteRequest
        q = QuoteRequest.objects.filter(pk=pk).first()
        if not q:
            return Response({"detail": "Not found."}, status=404)
        for f in ("status", "notes"):
            if f in request.data:
                setattr(q, f, request.data[f])
        q.save()
        return Response({"id": str(q.id), "status": q.status})


# ---------- Tenant drill-in: inspect + impersonate ----------

class TenantInspectView(views.APIView):
    """The connected dashboard: the owner's window into one tenant's internals."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        tenant = Tenant.objects.filter(pk=pk).first()
        if not tenant:
            return Response({"detail": "Not found."}, status=404)
        from apps.oric import models as oric_models
        from apps.people.models import Employee
        from apps.sar.models import SAR
        from apps.workflow.models import TaskStatus, WorkflowTask

        record_models = [
            oric_models.Publication, oric_models.ResearchGrant, oric_models.Patent,
            oric_models.Supervision, oric_models.OutreachActivity, oric_models.Award,
        oric_models.CourseFile, oric_models.CourseCLO,
        ]
        per_register = {}
        for m in record_models:
            qs = m.all_objects.filter(tenant=tenant)
            per_register[m._meta.model_name] = {
                r["status"]: r["n"] for r in qs.values("status").annotate(n=Count("id"))
            }
        pending_tasks = WorkflowTask.all_objects.filter(
            tenant=tenant, status=TaskStatus.PENDING).count()
        recent_users = list(
            User.objects.filter(tenant=tenant).order_by("-last_login")[:8]
            .values("username", "email", "last_login")
        )
        role_rows = (
            User.objects.filter(tenant=tenant)
            .values("roles__role").annotate(n=Count("id"))
        )
        return Response({
            "tenant": _serialize(tenant, with_stats=True),
            "registers": per_register,
            "pending_tasks": pending_tasks,
            "sars": SAR.all_objects.filter(tenant=tenant).count(),
            "role_distribution": {r["roles__role"] or "NONE": r["n"] for r in role_rows},
            "recent_users": [
                {"username": u["username"], "email": u["email"],
                 "last_login": u["last_login"].isoformat() if u["last_login"] else None}
                for u in recent_users
            ],
        })


class TenantImpersonateView(views.APIView):
    """Support access: short-lived token for the tenant's first admin, so the owner
    can enter the university's own dashboard and manage it with full context."""
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        tenant = Tenant.objects.filter(pk=pk).first()
        if not tenant:
            return Response({"detail": "Not found."}, status=404)
        target = (
            User.objects.filter(tenant=tenant, roles__role=Role.ADMIN).first()
            or User.objects.filter(tenant=tenant, roles__role=Role.REGISTRAR).first()
            or User.objects.filter(tenant=tenant).first()
        )
        if not target:
            return Response({"detail": "This university has no users yet."}, status=400)
        from datetime import timedelta
        from rest_framework_simplejwt.tokens import AccessToken
        token = AccessToken.for_user(target)
        token.set_exp(lifetime=timedelta(hours=2))
        token["impersonated_by"] = request.user.username
        from apps.audit.services import log
        log(request.user, "TENANT_IMPERSONATE", "accounts.User", target.pk,
            after={"tenant": tenant.code, "as_user": target.email, "hours": 2},
            ip=request.META.get("REMOTE_ADDR"))
        return Response({
            "access": str(token),
            "as_user": target.username, "as_email": target.email,
            "tenant": tenant.name, "expires_hours": 2,
        })


# ---------- Data Pool: cross-tenant staff explorer ----------

def _employee_record_counts(emp_ids):
    from apps.oric import models as oric_models
    record_models = [
        oric_models.Publication, oric_models.ResearchGrant, oric_models.Patent,
        oric_models.Supervision, oric_models.OutreachActivity, oric_models.Award,
        oric_models.CourseFile, oric_models.CourseCLO,
    ]
    counts = {}
    for m in record_models:
        for row in m.all_objects.filter(employee_id__in=emp_ids).values("employee_id", "status").annotate(n=Count("id")):
            c = counts.setdefault(str(row["employee_id"]), {"total": 0, "verified": 0})
            c["total"] += row["n"]
            if row["status"] == "VERIFIED":
                c["verified"] += row["n"]
    return counts


class PlatformStaffView(views.APIView):
    """Every staff record across every tenant — the whole datapool, owner-side."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.people.models import Employee
        qs = Employee.all_objects.select_related("tenant", "org_unit", "user").order_by("tenant__name", "full_name")
        tenant_id = request.GET.get("tenant")
        q = (request.GET.get("q") or "").strip()
        if tenant_id:
            qs = qs.filter(tenant_id=tenant_id)
        if q:
            qs = qs.filter(full_name__icontains=q) | qs.filter(p_no__icontains=q)
        rows = list(qs[:500])
        counts = _employee_record_counts([e.id for e in rows])
        return Response({"results": [{
            "id": str(e.id), "full_name": e.full_name, "p_no": e.p_no,
            "designation": e.designation, "department": getattr(e.org_unit, "name", ""),
            "email": getattr(e.user, "email", ""),
            "tenant": e.tenant.name if e.tenant else "", "tenant_code": e.tenant.code if e.tenant else "",
            "tenant_id": str(e.tenant_id) if e.tenant_id else None,
            "records": counts.get(str(e.id), {}).get("total", 0),
            "verified": counts.get(str(e.id), {}).get("verified", 0),
        } for e in rows]})


class PlatformStaffDetailView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.people.models import Employee
        e = Employee.all_objects.select_related("tenant", "org_unit", "user").filter(pk=pk).first()
        if not e:
            return Response({"detail": "Not found."}, status=404)
        from apps.oric import models as oric_models
        record_models = [
            ("publications", oric_models.Publication), ("grants", oric_models.ResearchGrant),
            ("patents", oric_models.Patent), ("supervisions", oric_models.Supervision),
            ("outreach", oric_models.OutreachActivity), ("awards", oric_models.Award),
        ]
        registers = {}
        for key, m in record_models:
            rows = []
            for r in m.all_objects.filter(employee=e).order_by("-created_at")[:100]:
                title = getattr(r, "title", None) or getattr(r, "name", None) or str(r.id)[:8]
                rows.append({
                    "id": str(r.id), "title": str(title)[:160], "status": r.status,
                    "year": getattr(r, "year", None), "created_at": r.created_at.isoformat(),
                })
            registers[key] = rows
        return Response({
            "employee": {
                "id": str(e.id), "full_name": e.full_name, "p_no": e.p_no,
                "designation": e.designation, "department": getattr(e.org_unit, "name", ""),
                "email": getattr(e.user, "email", ""), "joining_date": e.date_of_joining,
                "tenant": e.tenant.name if e.tenant else "", "tenant_id": str(e.tenant_id),
            },
            "registers": registers,
        })


# ---------- Reports: template-driven bulk SAR generation ----------

class PlatformReportTemplatesView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.forms.models import FormTemplate
        from apps.sar.models import EvaluationCycle
        tenant_id = request.GET.get("tenant")
        out = []
        for tenant in Tenant.objects.all().order_by("name"):
            if tenant_id and str(tenant.id) != tenant_id:
                continue
            tpls = FormTemplate.all_objects.filter(tenant=tenant, is_active=True)
            cycles = EvaluationCycle.all_objects.filter(tenant=tenant).order_by("-period_from")
            out.append({
                "tenant_id": str(tenant.id), "tenant": tenant.name, "code": tenant.code,
                "templates": [{
                    "id": str(t.id), "name": t.name, "doc_type": t.doc_type, "version": t.version,
                    "sections": t.sections.count(),
                    "parameters": sum(s.parameters.count() for s in t.sections.all()),
                } for t in tpls],
                "cycles": [{
                    "id": str(c.id), "name": c.name, "status": c.status,
                    "period_from": c.period_from, "period_to": c.period_to,
                } for c in cycles],
            })
        return Response({"results": out})


def generate_sar_reports(tenant, cycle, employee_id=None):
    """Shared manual/scheduled publication engine."""
    from apps.people.models import Employee
    from apps.sar.engine import prefill_sar, score_sar
    from apps.sar.models import SAR
    from apps.core.tenancy import tenant_context

    created = updated = errors = 0
    from apps.people.models import ACADEMIC_DESIGNATIONS
    emp_qs = Employee.all_objects.filter(tenant=tenant, designation__in=ACADEMIC_DESIGNATIONS)
    if employee_id:
        emp_qs = emp_qs.filter(pk=employee_id)
    with tenant_context(tenant):
        for emp in emp_qs:
            try:
                sar, was_created = SAR.all_objects.get_or_create(
                    tenant=tenant, cycle=cycle, employee=emp, version=1,
                    defaults={"status": "DRAFT"})
                prefill_sar(sar)
                score_sar(sar)
                sar.save()
                created += 1 if was_created else 0
                updated += 0 if was_created else 1
            except Exception:
                errors += 1
    return {"created": created, "rescored": updated, "errors": errors}


class PlatformReportGenerateView(views.APIView):
    """Bulk-generate SARs from the datapool: for every staff member of the tenant,
    create the cycle SAR if missing, prefill from verified pool records, score it.
    This is the 'publish on demand' engine — scheduling comes on top of this."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.people.models import Employee
        from apps.sar.engine import prefill_sar, score_sar
        from apps.sar.models import EvaluationCycle, SAR

        tenant = Tenant.objects.filter(pk=request.data.get("tenant_id")).first()
        cycle = EvaluationCycle.all_objects.filter(pk=request.data.get("cycle_id")).first()
        if not tenant or not cycle or cycle.tenant_id != tenant.id:
            return Response({"detail": "Valid tenant_id and cycle_id required."}, status=400)

        stats = generate_sar_reports(tenant, cycle, request.data.get("employee_id"))
        return Response({"tenant": tenant.name, "cycle": cycle.name, **stats})


class PlatformHesExportView(views.APIView):
    """HEC HES Faculty Detail 2023-24/2024-25 workbook for one tenant."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        tenant = Tenant.objects.filter(pk=request.GET.get("tenant_id")).first()
        if not tenant:
            return Response({"detail": "Valid tenant_id required."}, status=400)
        from .reporting import hes_xlsx_response
        resp = hes_xlsx_response(tenant)
        from apps.audit.services import audit_file_output
        audit_file_output(request, "PLATFORM_REPORT_EXPORT", "core.Tenant", tenant.pk,
                          resp.content, tenant=tenant, extra={"report": "hes", "tenant": tenant.code})
        return resp


class PlatformEmployeeCvView(views.APIView):
    """Generated faculty CV PDF for one employee anywhere in the datapool."""
    permission_classes = [IsAuthenticated]

    def get(self, request, employee_id):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.people.models import Employee
        emp = Employee.all_objects.select_related("org_unit", "faculty").filter(pk=employee_id).first()
        if not emp:
            return Response({"detail": "Not found."}, status=404)
        cv_format = request.GET.get("cv_format", "academic")
        output = request.GET.get("output", "pdf")
        if cv_format not in ("academic", "compact", "dossier"):
            return Response({"detail": "cv_format must be academic, compact or dossier."}, status=400)
        if output not in ("html", "pdf", "docx"):
            return Response({"detail": "output must be html, pdf or docx."}, status=400)
        from .reporting import faculty_cv_output_response
        resp = faculty_cv_output_response(emp, cv_format, output)
        from apps.audit.services import audit_file_output
        audit_file_output(request, "PLATFORM_CV_GENERATE", "people.Employee", emp.pk,
                          resp.content, tenant=emp.tenant,
                          extra={"cv_format": cv_format, "output": output, "subject": emp.p_no})
        return resp


class PlatformTenantWorkbookView(views.APIView):
    """Tenant-level generated workbooks: HEC HES, QEC self-assessment, PREE portfolio."""
    permission_classes = [IsAuthenticated]
    generators = {}

    def get(self, request, report):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        tenant = Tenant.objects.filter(pk=request.GET.get("tenant_id")).first()
        if not tenant:
            return Response({"detail": "Valid tenant_id required."}, status=400)
        from . import reporting
        fn = {
            "hes": reporting.hes_xlsx_response,
            "qec": reporting.qec_self_assessment_response,
            "pree": reporting.pree_program_review_response,
            "ripe": reporting.ripe_portfolio_response,
        }.get(report)
        if not fn:
            return Response({"detail": "Unknown report."}, status=404)
        resp = fn(tenant)
        from apps.audit.services import audit_file_output
        audit_file_output(request, "PLATFORM_REPORT_EXPORT", "core.Tenant", tenant.pk,
                          resp.content, tenant=tenant, extra={"report": report, "tenant": tenant.code})
        return resp


class PlatformTtsDossierView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, employee_id):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.people.models import Employee
        emp = Employee.all_objects.filter(pk=employee_id).first()
        if not emp:
            return Response({"detail": "Not found."}, status=404)
        from .reporting import tts_dossier_response
        resp = tts_dossier_response(emp)
        from apps.audit.services import audit_file_output
        audit_file_output(request, "PLATFORM_TTS_GENERATE", "people.Employee", emp.pk,
                          resp.content, tenant=emp.tenant, extra={"subject": emp.p_no})
        return resp


class PlatformReportSchedulesView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.core.models import ReportSchedule
        qs = ReportSchedule.objects.select_related("tenant", "cycle").order_by("-run_at")
        if request.GET.get("tenant"):
            qs = qs.filter(tenant_id=request.GET["tenant"])
        return Response({"results": [{
            "id": str(x.id), "tenant_id": str(x.tenant_id), "tenant": x.tenant.name,
            "cycle_id": str(x.cycle_id), "cycle": x.cycle.name, "run_at": x.run_at,
            "status": x.status, "last_run_at": x.last_run_at, "result": x.result, "error": x.error,
        } for x in qs[:200]]})

    def post(self, request):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from django.utils.dateparse import parse_datetime
        from apps.core.models import ReportSchedule
        from apps.sar.models import EvaluationCycle
        tenant = Tenant.objects.filter(pk=request.data.get("tenant_id")).first()
        cycle = EvaluationCycle.all_objects.filter(pk=request.data.get("cycle_id")).first()
        run_at = parse_datetime(request.data.get("run_at") or "")
        if not tenant or not cycle or cycle.tenant_id != tenant.id or not run_at:
            return Response({"detail": "Valid tenant_id, cycle_id and run_at required."}, status=400)
        x = ReportSchedule.objects.create(
            tenant=tenant, cycle=cycle, run_at=run_at, created_by=request.user)
        return Response({"id": str(x.id), "status": x.status}, status=201)


class PlatformReportSarsView(views.APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.sar.models import SAR
        qs = SAR.all_objects.select_related("employee", "cycle", "tenant").order_by("tenant__name", "employee__full_name")
        if request.GET.get("tenant"):
            qs = qs.filter(tenant_id=request.GET["tenant"])
        if request.GET.get("cycle"):
            qs = qs.filter(cycle_id=request.GET["cycle"])
        return Response({"results": [{
            "id": str(s.id), "employee_id": str(s.employee_id), "employee": s.employee.full_name, "p_no": s.employee.p_no,
            "tenant": s.tenant.name if s.tenant else "", "cycle": s.cycle.name,
            "status": s.status, "total_claimed": str(s.total_claimed), "total_verified": str(s.total_verified),
            "updated_at": s.updated_at.isoformat(),
        } for s in qs[:500]]})


class PlatformSarDetailView(views.APIView):
    """The viewable generated report: template structure overlaid with scored values."""
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        if not _is_platform_admin(request.user):
            return Response({"detail": "Platform owner only."}, status=403)
        from apps.sar.models import SAR
        s = SAR.all_objects.select_related(
            "employee", "employee__org_unit", "cycle", "cycle__template", "tenant"
        ).prefetch_related("values__parameter").filter(pk=pk).first()
        if not s:
            return Response({"detail": "Not found."}, status=404)
        tpl = s.cycle.template
        values_by_param = {str(v.parameter_id): v for v in s.values.all()}
        sections = []
        for sec in tpl.sections.all().order_by("order"):
            params = []
            for p in sec.parameters.all().order_by("order"):
                v = values_by_param.get(str(p.id))
                params.append({
                    "id": str(p.id), "label": p.label, "input_type": p.field_type,
                    "max_marks": str(p.cap) if p.cap is not None else None,
                    "number": str(v.number) if v and v.number is not None else None,
                    "text": v.text if v else "",
                    "option_value": v.option_value if v else "",
                    "rows": v.rows if v else [],
                    "claimed_score": str(v.claimed_score) if v and v.claimed_score is not None else None,
                    "verified_score": str(v.verified_score) if v and v.verified_score is not None else None,
                    "source": v.source if v else None,
                })
            sections.append({"key": sec.key, "title": sec.title, "order": sec.order, "parameters": params})
        return Response({
            "id": str(s.id), "status": s.status,
            "employee": s.employee.full_name, "p_no": s.employee.p_no,
            "designation": s.employee.designation,
            "department": getattr(s.employee.org_unit, "name", ""),
            "tenant": s.tenant.name if s.tenant else "",
            "cycle": s.cycle.name, "template": f"{tpl.name} v{tpl.version}",
            "total_claimed": str(s.total_claimed), "total_verified": str(s.total_verified),
            "grade_label": s.grade_label, "increment_eligible": s.increment_eligible,
            "appreciation_letter": s.appreciation_letter, "updated_at": s.updated_at.isoformat(),
            "sections": sections,
        })
