"""Authorization helpers for tenant-scoped business permissions.

Django's `is_staff`/`is_superuser` flags are reserved for the platform
operator console. University-level administration is represented by explicit
UNI-MASS roles instead.
"""

TENANT_ADMIN_ROLES = frozenset({"ADMIN", "REGISTRAR"})


def has_any_role(user, roles):
    """True when the user holds one of `roles` in their own tenant.

    The explicit tenant predicate is defense-in-depth: TenantManager normally
    applies the request boundary already, but authorization helpers must not
    become cross-tenant when called from a command or other unscoped context.
    Legacy tenant-less test fixtures are still supported through null/null
    matching; production tenant users require an exact tenant match.
    """
    if not getattr(user, "is_authenticated", False):
        return False
    tenant_id = getattr(user, "tenant_id", None)
    qs = user.roles.filter(role__in=tuple(roles))
    if tenant_id is None:
        return qs.filter(tenant__isnull=True).exists()
    return qs.filter(tenant_id=tenant_id).exists()


def is_tenant_admin(user):
    return has_any_role(user, TENANT_ADMIN_ROLES)


def is_platform_admin(user):
    """Tenant-less holder of the platform owner role."""
    return bool(
        getattr(user, "is_authenticated", False)
        and getattr(user, "is_active", False)
        and getattr(user, "tenant_id", None) is None
        and user.roles.filter(role="PLATFORM_ADMIN", tenant__isnull=True).exists()
    )


def is_platform_operator(user):
    """Raw platform-console operator: tenant-less superuser + owner role."""
    return bool(
        is_platform_admin(user)
        and getattr(user, "is_staff", False)
        and getattr(user, "is_superuser", False)
    )


def is_university_admin(user):
    """University system administrator inside their own tenant."""
    return bool(
        getattr(user, "is_authenticated", False)
        and getattr(user, "is_active", False)
        and getattr(user, "tenant_id", None) is not None
        and has_any_role(user, ("ADMIN",))
    )
