"""Multi-tenancy infrastructure — the SaaS datapool foundation.

Design (see multi-reports.md Part VI):
- Every tenant-scoped row carries a `tenant` FK (inherited from TimeStampedModel).
- The current tenant is resolved once per request by TenantMiddleware and stored
  in a contextvar. TenantManager auto-filters querysets whenever a tenant is in
  context — no view may ever cross tenants by accident.
- `None` in context means unfiltered: correct for the platform owner
  (tenant-less PLATFORM_ADMIN), management commands, and tests.
- `all_objects` is the explicit escape hatch for platform-level operations
  (provisioning, cross-tenant stats) — its use is always deliberate.
"""

import contextvars

from django.db import models

_current_tenant = contextvars.ContextVar("unimass_current_tenant", default=None)


def set_current_tenant(tenant):
    return _current_tenant.set(tenant)


def get_current_tenant():
    return _current_tenant.get()


def reset_current_tenant(token):
    _current_tenant.reset(token)


class tenant_context:
    """Explicit tenant scope for management commands, seeds, tests, provisioning."""

    def __init__(self, tenant):
        self.tenant = tenant
        self.token = None

    def __enter__(self):
        self.token = set_current_tenant(self.tenant)
        return self.tenant

    def __exit__(self, *exc):
        reset_current_tenant(self.token)
        return False


class TenantQuerySet(models.QuerySet):
    """Pins the tenant filter at chain time, not just construction time.

    Why: DRF viewsets declare `queryset = Model.objects...` as a class attribute,
    built once at import (no tenant in context). GenericAPIView.get_queryset then
    calls `.all()` per request — a chain, which never re-enters the manager.
    Filtering only in the manager would silently leak across tenants, so the
    filter is re-applied here at chain time, inside the request lifecycle."""

    def _chain(self, **kwargs):
        clone = super()._chain(**kwargs)
        if not getattr(self, "_tenant_pinned", False):
            tenant = get_current_tenant()
            if tenant is not None:
                clone._tenant_pinned = True  # set before filter() re-enters chain
                clone = clone.filter(tenant_id=tenant.pk)
                clone._tenant_pinned = True
        return clone


class TenantManager(models.Manager):
    """Auto-scopes querysets to the context tenant. Absent context = unfiltered
    (platform operations, commands); a set tenant = hard isolation."""

    def get_queryset(self):
        qs = TenantQuerySet(self.model, using=self._db)
        tenant = get_current_tenant()
        if tenant is not None:
            qs = qs.filter(tenant=tenant)
            qs._tenant_pinned = True
        return qs


def set_postgres_rls_context(user, tenant):
    """Best-effort database defense-in-depth for PostgreSQL deployments.

    The ORM TenantManager remains the primary isolation layer. When the
    operator has run `enable_tenant_rls`, these GUCs let row-level policies
    enforce the same boundary even if application code forgets a filter.
    """
    from django.db import connection
    if connection.vendor != "postgresql":
        return
    tenant_id = str(tenant.id) if tenant is not None else ""
    # Do not query role rows here: once RLS is enabled those rows are themselves
    # tenant-protected. Owner accounts are tenant-less by design (plus superuser).
    is_platform = bool(
        user is not None and getattr(user, "is_authenticated", False) and (
            user.is_superuser or getattr(user, "tenant_id", None) is None))
    with connection.cursor() as cur:
        cur.execute("SELECT set_config('app.current_tenant', %s, false)", [tenant_id])
        cur.execute("SELECT set_config('app.is_platform_admin', %s, false)", ["on" if is_platform else "off"])


def clear_postgres_rls_context():
    from django.db import connection
    if connection.vendor != "postgresql":
        return
    try:
        with connection.cursor() as cur:
            cur.execute("SELECT set_config('app.current_tenant', '', false)")
            cur.execute("SELECT set_config('app.is_platform_admin', 'off', false)")
    except Exception:
        pass


class TenantMiddleware:
    """Resolve the tenant from the authenticated user once per request.
    Must run after AuthenticationMiddleware."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        tenant = None
        # Session auth populates request.user here; JWT does not — DRF authenticates
        # inside the view, after middleware. Resolve the bearer token ourselves so
        # the tenant context exists for the whole request lifecycle.
        # Must mirror DRF's CookieJWTAuthentication exactly: a cookie-only GET that
        # authenticates in the view but not here would run with no tenant filter.
        if (user is None or not user.is_authenticated) and (
                "HTTP_AUTHORIZATION" in request.META or "unimass_access" in request.COOKIES):
            try:
                from apps.core.auth import CookieJWTAuthentication
                result = CookieJWTAuthentication().authenticate(request)
                if result:
                    user = result[0]
            except Exception:
                user = None
        if user is not None and getattr(user, "is_authenticated", False):
            tenant = getattr(user, "tenant", None)
        if tenant is not None:
            from django.http import JsonResponse
            from django.utils import timezone
            inactive = not tenant.is_active or tenant.status == "SUSPENDED"
            expired = tenant.status == "EXPIRED" or (
                tenant.subscription_expires is not None and tenant.subscription_expires < timezone.now().date())
            if inactive:
                return JsonResponse(
                    {"detail": "This university subscription is suspended — contact the platform owner."},
                    status=403)
            if expired and request.method not in ("GET", "HEAD", "OPTIONS"):
                return JsonResponse(
                    {"detail": "This university subscription has expired — read-only access only."},
                    status=403)
        token = set_current_tenant(tenant)
        rls_active = False
        try:
            set_postgres_rls_context(user, tenant)
            rls_active = True
            return self.get_response(request)
        finally:
            if rls_active:
                clear_postgres_rls_context()
            reset_current_tenant(token)
