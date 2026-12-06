"""Enable PostgreSQL row-level security on all TenantModel tables.

Run after migrations in production. This is intentionally a separate operational
step: correct RLS also requires a least-privileged application database role
that is neither a superuser nor the table owner. The command refuses nothing,
but prints that operational warning every time.
"""
from django.apps import apps
from django.core.management.base import BaseCommand
from django.db import connection

from apps.core.models import TenantModel
from apps.core.tenancy import TenantManager


class Command(BaseCommand):
    help = "Enable PostgreSQL RLS tenant-isolation policies on tenant-owned tables."

    def add_arguments(self, parser):
        parser.add_argument("--no-force", action="store_true", help="Do not FORCE RLS on table owners")

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            self.stderr.write("RLS hardening requires PostgreSQL; current database is not PostgreSQL.")
            return
        tables = []
        for model in apps.get_models():
            tenant_managed = isinstance(getattr(model, "objects", None), TenantManager)
            if (issubclass(model, TenantModel) or tenant_managed) and not model._meta.abstract:
                tables.append((model._meta.db_table, model._meta.label))
        with connection.cursor() as cur:
            for table, label in sorted(set(tables)):
                cur.execute(f'ALTER TABLE "{table}" ENABLE ROW LEVEL SECURITY')
                if not options["no_force"]:
                    cur.execute(f'ALTER TABLE "{table}" FORCE ROW LEVEL SECURITY')
                cur.execute(f'DROP POLICY IF EXISTS tenant_isolation ON "{table}"')
                cur.execute(
                    f'''CREATE POLICY tenant_isolation ON "{table}"
                        USING (
                          current_setting('app.is_platform_admin', true) = 'on'
                          OR tenant_id::text = current_setting('app.current_tenant', true)
                        )
                        WITH CHECK (
                          current_setting('app.is_platform_admin', true) = 'on'
                          OR tenant_id::text = current_setting('app.current_tenant', true)
                        )'''
                )
                self.stdout.write(f"RLS enabled: {label} ({table})")
        self.stdout.write(self.style.WARNING(
            "Operational requirement: the application DB role must not be a superuser, "
            "BYPASSRLS, or (when FORCE is used) the migration/table-owner role. Use separate "
            "migration and runtime roles for real defense-in-depth."
        ))
