from django.contrib.admin.apps import AdminConfig


class UniMassAdminConfig(AdminConfig):
    default_site = "apps.core.admin_site.UniMassAdminSite"
