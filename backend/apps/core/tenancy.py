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


class TenantManager(models.Manager):
    """Auto-scopes querysets to the context tenant. Absent context = unfiltered
    (platform operations, commands); a set tenant = hard isolation."""

    def get_queryset(self):
        qs = super().get_queryset()
        tenant = get_current_tenant()
        if tenant is not None:
            qs = qs.filter(tenant=tenant)
        return qs


class TenantMiddleware:
    """Resolve the tenant from the authenticated user once per request.
    Must run after AuthenticationMiddleware."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        user = getattr(request, "user", None)
        tenant = None
        if user is not None and user.is_authenticated:
            tenant = getattr(user, "tenant", None)
        token = set_current_tenant(tenant)
        try:
            return self.get_response(request)
        finally:
            reset_current_tenant(token)
