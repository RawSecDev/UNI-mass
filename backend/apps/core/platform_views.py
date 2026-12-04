"""Platform-owner API — Tier 1 of the SaaS structure (multi-reports.md §6.1).

Only PLATFORM_ADMINs (or superusers) cross the tenant boundary here: every
query deliberately uses `all_objects` / tenant-explicit filtering.
"""
import secrets

from django.contrib.auth import get_user_model
from django.db.models import Count
from rest_framework import status, views
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.models import Role, Scope, UserRole
from apps.core.models import Tenant

User = get_user_model()

RECORD_MODELS = None  # lazy — populated per request to avoid app-loading cycles


def _is_platform_admin(user):
    return user.is_superuser or user.roles.filter(role=Role.PLATFORM_ADMIN).exists()


def _tenant_stats(tenant):
    from apps.oric import models as oric_models
    from apps.people.models import Employee

    record_models = [
        oric_models.Publication, oric_models.ResearchGrant, oric_models.Patent,
        oric_models.Supervision, oric_models.OutreachActivity, oric_models.Award,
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
            or User.objects.filter(tenant=tenant, is_staff=True).first()
            or User.objects.filter(tenant=tenant).first()
        )
        if not target:
            return Response({"detail": "This university has no users yet."}, status=400)
        from datetime import timedelta
        from rest_framework_simplejwt.tokens import AccessToken
        token = AccessToken.for_user(target)
        token.set_exp(lifetime=timedelta(hours=2))
        token["impersonated_by"] = request.user.username
        return Response({
            "access": str(token),
            "as_user": target.username, "as_email": target.email,
            "tenant": tenant.name, "expires_hours": 2,
        })
