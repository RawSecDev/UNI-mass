"""Role-aware dashboard aggregates — one round-trip for the landing page."""
from django.conf import settings
from django.db.models import Count, Q
from rest_framework import response, views

from apps.accounts.permissions import (
    is_platform_admin,
    is_tenant_admin,
    is_university_admin,
)
from apps.org.models import AuthorityAssignment
from apps.oric import models as oric_models
from apps.sar.models import SAR, EvaluationCycle
from apps.sar.serializers import SARSerializer
from apps.workflow.models import TaskStatus, WorkflowTask
from apps.workflow.serializers import TaskSerializer

ACTIVITY_MODELS = [
    oric_models.Publication, oric_models.ResearchGrant, oric_models.Project,
    oric_models.Patent, oric_models.Startup, oric_models.Award,
    oric_models.Supervision, oric_models.OutreachActivity,
    oric_models.ConsultancyAgreement, oric_models.Technology,
    oric_models.IndustryLinkage, oric_models.InventionDisclosure,
    oric_models.CourseFile, oric_models.CourseCLO,
]


def _my_employee(user):
    from apps.people.models import Employee
    return Employee.objects.filter(user=user).first()


def _tasks_for(user):
    return WorkflowTask.objects.filter(
        assignee=user, status=TaskStatus.PENDING
    ).select_related("stage", "instance__definition")


def _sar_scope_qs(user, my_sars):
    """SARs visible as an authority: pending tasks assigned to me."""
    task_sar_ids = (
        _tasks_for(user)
        .filter(instance__subject_type__model="sar")
        .values_list("instance__subject_id", flat=True)
    )
    return SAR.objects.filter(
        Q(employee__user=user) | Q(pk__in=list(task_sar_ids))
    ).select_related("employee", "cycle")


def _oric_counts(user, employee):
    """Per-register status tallies — own rows for faculty, all rows for ORIC/staff."""
    officer = is_tenant_admin(user) or user.roles.filter(role="ORIC").exists()
    out = {}
    for model in ACTIVITY_MODELS:
        qs = model.objects.all() if officer else model.objects.filter(employee=employee)
        key = model._meta.model_name
        out[key] = {r["status"]: r["n"] for r in qs.values("status").annotate(n=Count("id"))}
    return out


def _duplicate_warnings(user, employee):
    """Actionable duplicate detection across the highest-risk identity fields."""
    officer = is_tenant_admin(user) or user.roles.filter(role="ORIC").exists()
    warnings = []

    def scoped(model):
        return model.objects.all() if officer else model.objects.filter(employee=employee)

    for label, model, field in (
        ("publication DOI", oric_models.Publication, "doi"),
        ("grant number", oric_models.ResearchGrant, "grant_number"),
        ("patent application number", oric_models.Patent, "application_number"),
    ):
        rows = (scoped(model).exclude(**{field: ""}).values(field).annotate(n=Count("id")).filter(n__gt=1))
        for row in rows[:10]:
            warnings.append({
                "kind": label, "value": row[field], "count": row["n"],
                "message": f"{row['n']} records share {label} '{row[field]}'",
            })
    return warnings


class UserGuideView(views.APIView):
    """Protected local-demo tester guide. Never expose credentials in static assets."""

    def get(self, request):
        if not (is_platform_admin(request.user) or is_university_admin(request.user)):
            return response.Response(
                {"detail": "Demo user guide is available to the platform owner and university system administrators only."},
                status=403,
            )
        guide_path = settings.BASE_DIR / "docs" / "user-guide.md"
        if not guide_path.exists():
            return response.Response({"detail": "User guide is not installed on this server."}, status=404)
        result = response.Response({
            "title": "UNI-MASS demo user guide",
            "markdown": guide_path.read_text(encoding="utf-8"),
        })
        result["Cache-Control"] = "private, no-store"
        return result


class TenantWorkbookView(views.APIView):
    """Tenant-facing institutional workbook exports for university officers.

    The platform-owner console has cross-tenant exports; this endpoint is the
    visible tenant-side equivalent and is intentionally limited to the current
    request tenant plus administrative/quality-assurance roles.
    """
    allowed_roles = {"ADMIN", "REGISTRAR", "ORIC", "VC", "DEAN"}

    def get(self, request, report):
        roles = {r.role for r in request.user.roles.all()}
        if not roles.intersection(self.allowed_roles):
            return response.Response({"detail": "University report access requires ADMIN, REGISTRAR, ORIC, VC or DEAN."}, status=403)
        tenant = getattr(request, "tenant", None) or getattr(request.user, "tenant", None)
        if tenant is None:
            return response.Response({"detail": "Tenant account required."}, status=400)
        from . import reporting
        fn = {
            "hes": reporting.hes_xlsx_response,
            "qec": reporting.qec_self_assessment_response,
            "pree": reporting.pree_program_review_response,
            "ripe": reporting.ripe_portfolio_response,
        }.get(report)
        if not fn:
            return response.Response({"detail": "Unknown report."}, status=404)
        resp = fn(tenant)
        from apps.audit.services import audit_file_output
        audit_file_output(request, "TENANT_REPORT_EXPORT", "core.Report", report,
                          resp.content, tenant=tenant, extra={"report": report, "tenant": tenant.code})
        return resp


class DashboardView(views.APIView):
    def get(self, request):
        user = request.user
        employee = _my_employee(user)
        roles = [r.role for r in user.roles.all()]
        tasks = _tasks_for(user)

        # pending tasks serialized for the queue panel
        inbox = TaskSerializer(tasks.order_by("created_at")[:10], many=True).data
        by_stage = {
            r["stage__key"]: r["n"]
            for r in tasks.values("stage__key").annotate(n=Count("id"))
        }

        # my SARs (as faculty) — latest first
        my_sars = SAR.objects.filter(employee__user=user).select_related("cycle").order_by("-created_at")
        latest = my_sars.first()

        # authority scope: SARs on my desk now
        desk_sars = _sar_scope_qs(user, my_sars).exclude(employee__user=user)

        posts = AuthorityAssignment.objects.filter(
            user=user, end_date__isnull=True
        ).select_related("post", "post__org_unit")

        cycle = EvaluationCycle.objects.filter(status="OPEN").first()
        sar_status_counts = None
        if any(r in ("HOD", "DEAN", "VC", "ADMIN", "REGISTRAR") for r in roles):
            scope = SAR.objects.all() if ("VC" in roles or "ADMIN" in roles or "REGISTRAR" in roles) else desk_sars
            sar_status_counts = {
                r["status"]: r["n"] for r in scope.values("status").annotate(n=Count("id"))
            }

        return response.Response({
            "roles": roles,
            "posts": [
                {"title": p.post.title, "kind": p.post.kind,
                 "org_unit": p.post.org_unit.name if p.post.org_unit else "university-wide"}
                for p in posts
            ],
            "cycle": {"name": cycle.name, "id": str(cycle.id)} if cycle else None,
            "pending_count": tasks.count(),
            "tasks_by_stage": by_stage,
            "inbox": inbox,
            "latest_sar": SARSerializer(latest).data if latest else None,
            "sar_status_counts": sar_status_counts,
            "desk_sars": SARSerializer(desk_sars, many=True).data,
            "oric_counts": _oric_counts(user, employee),
            "duplicate_warnings": _duplicate_warnings(user, employee),
            "has_employee": employee is not None,
        })


DEFAULT_TENANT_SETTINGS = {
    "branding": {
        "portal_title": "UNI-MASS",
        "primary_color": "#ffae00",
        "footer_note": "University Management, Appraisal & Services Suite",
    },
    "security": {
        "require_evidence_for_verification": True,
        "strict_profile_verification": True,
        "allow_test_provisioning": False,
    },
    "reports": {
        "default_period_kind": "ACADEMIC_YEAR",
        "show_quality_warnings": True,
    },
}


def _tenant_settings_key(tenant):
    return f"tenant-settings:{tenant.code}"


def _settings_for(tenant):
    from .models import TenantSetting
    row, _ = TenantSetting.objects.get_or_create(key=_tenant_settings_key(tenant), defaults={"value": {}})
    merged = {k: dict(v) for k, v in DEFAULT_TENANT_SETTINGS.items()}
    for group, values in (row.value or {}).items():
        if group in merged and isinstance(values, dict):
            merged[group].update({k: v for k, v in values.items() if k in merged[group]})
    return row, merged


class TenantAdminSettingsView(views.APIView):
    """Tenant-owned operational configuration exposed in the settings UI."""

    def _tenant(self, request):
        from apps.core.tenancy import get_current_tenant
        tenant = get_current_tenant() or getattr(request.user, "tenant", None)
        if tenant is None or not is_tenant_admin(request.user):
            return None
        return tenant

    def get(self, request):
        tenant = self._tenant(request)
        if tenant is None:
            return response.Response({"detail": "Tenant ADMIN/REGISTRAR access required."}, status=403)
        _, settings_data = _settings_for(tenant)
        from apps.notifications.models import EmailTemplate
        templates = EmailTemplate.objects.order_by("key")
        return response.Response({
            "tenant": {"name": tenant.name, "code": tenant.code, "contact_email": tenant.contact_email},
            "settings": settings_data,
            "email_templates": [
                {"id": str(t.pk), "key": t.key, "subject": t.subject, "body": t.body}
                for t in templates
            ],
        })

    def patch(self, request):
        tenant = self._tenant(request)
        if tenant is None:
            return response.Response({"detail": "Tenant ADMIN/REGISTRAR access required."}, status=403)
        data = request.data or {}
        changed = []
        if "name" in data:
            name = str(data.get("name") or "").strip()
            if not name:
                return response.Response({"detail": "Tenant name cannot be empty."}, status=400)
            tenant.name = name
            changed.append("name")
        if "contact_email" in data:
            tenant.contact_email = str(data.get("contact_email") or "").strip()
            changed.append("contact_email")
        if changed:
            tenant.save(update_fields=changed)
        if "settings" in data:
            row, current = _settings_for(tenant)
            incoming = data.get("settings") or {}
            for group in DEFAULT_TENANT_SETTINGS:
                values = incoming.get(group)
                if not isinstance(values, dict):
                    continue
                for key, value in values.items():
                    if key in DEFAULT_TENANT_SETTINGS[group]:
                        current[group][key] = value
            row.value = current
            row.save(update_fields=["value"])
        from apps.audit.services import log
        log(request.user, "TENANT_SETTINGS_UPDATE", "core.Tenant", tenant.pk,
            after={"tenant": tenant.code, "settings": bool(data.get("settings")), "tenant_fields": changed})
        return self.get(request)


class EmailTemplateSettingsView(views.APIView):
    """Create/update tenant email templates used by notification workflows."""

    def _authorized(self, request):
        tenant = getattr(request.user, "tenant", None)
        return tenant if tenant and is_tenant_admin(request.user) else None

    def post(self, request):
        tenant = self._authorized(request)
        if tenant is None:
            return response.Response({"detail": "Tenant ADMIN/REGISTRAR access required."}, status=403)
        key = str(request.data.get("key") or "").strip()
        subject = str(request.data.get("subject") or "").strip()
        body = str(request.data.get("body") or "").strip()
        if not key or not subject or not body:
            return response.Response({"detail": "key, subject and body are required."}, status=400)
        from apps.notifications.models import EmailTemplate
        tpl, created = EmailTemplate.objects.update_or_create(
            key=key, defaults={"subject": subject, "body": body, "tenant": tenant})
        return response.Response({"id": str(tpl.pk), "key": tpl.key, "subject": tpl.subject, "body": tpl.body},
                                 status=201 if created else 200)

    def patch(self, request, pk=None):
        tenant = self._authorized(request)
        if tenant is None:
            return response.Response({"detail": "Tenant ADMIN/REGISTRAR access required."}, status=403)
        from apps.notifications.models import EmailTemplate
        tpl = EmailTemplate.objects.filter(pk=pk).first()
        if not tpl:
            return response.Response({"detail": "Template not found."}, status=404)
        for field in ("subject", "body"):
            if field in request.data:
                setattr(tpl, field, str(request.data.get(field) or ""))
        tpl.save(update_fields=["subject", "body"])
        return response.Response({"id": str(tpl.pk), "key": tpl.key, "subject": tpl.subject, "body": tpl.body})
