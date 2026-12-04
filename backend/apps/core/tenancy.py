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
        if (user is None or not user.is_authenticated) and "HTTP_AUTHORIZATION" in request.META:
            try:
                from rest_framework_simplejwt.authentication import JWTAuthentication
                result = JWTAuthentication().authenticate(request)
                if result:
                    user = result[0]
            except Exception:
                user = None
        if user is not None and getattr(user, "is_authenticated", False):
            tenant = getattr(user, "tenant", None)
        if tenant is not None and not tenant.is_active:
            from django.http import JsonResponse
            return JsonResponse(
                {"detail": "This university subscription is suspended — contact the platform owner."},
                status=403)
        token = set_current_tenant(tenant)
        try:
            return self.get_response(request)
        finally:
            reset_current_tenant(token)
