from django.core.management.base import BaseCommand

from apps.core.models import Tenant
from apps.core.tenancy import tenant_context
from apps.org.uaf_hierarchy import seed_uaf_hierarchy


class Command(BaseCommand):
    help = "Idempotently seed the official UAF faculty/institute/department hierarchy."

    def add_arguments(self, parser):
        parser.add_argument("--tenant", help="Tenant code to seed. Defaults to every active tenant.")

    def handle(self, *args, **opts):
        tenants = Tenant.objects.filter(is_active=True)
        if opts.get("tenant"):
            tenants = tenants.filter(code=opts["tenant"])
        if not tenants.exists():
            self.stderr.write(self.style.ERROR("No matching active tenant found."))
            return
        for tenant in tenants:
            with tenant_context(tenant):
                result = seed_uaf_hierarchy()
            self.stdout.write(self.style.SUCCESS(
                f"{tenant.code}: UAF hierarchy ready — {result['faculties']} faculties, {result['units']} organisational units"
            ))
