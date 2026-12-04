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
