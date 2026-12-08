from django.contrib.admin import AdminSite

from apps.accounts.permissions import is_platform_operator


class UniMassAdminSite(AdminSite):
    """Raw database console for platform operators only.

    University administrators use tenant-scoped application screens. Django's
    default staff-only gate is intentionally tightened because staff status has
    historically been reused for tenant-support workflows.
    """

    site_header = "UNI-MASS platform administration"
    site_title = "UNI-MASS platform admin"
    index_title = "Platform administration"

    def has_permission(self, request):
        return is_platform_operator(request.user)
