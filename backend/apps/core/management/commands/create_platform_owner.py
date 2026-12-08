"""Create/update the Tier-1 platform owner — the SaaS operator, tenant-less by design."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.accounts.models import Role, Scope, UserRole

User = get_user_model()


class Command(BaseCommand):
    help = "Create the platform owner account (PLATFORM_ADMIN, no tenant)."

    def add_arguments(self, parser):
        parser.add_argument("--email", required=True)
        parser.add_argument("--password", required=True)
        parser.add_argument("--username", default="owner")

    def handle(self, *args, **opts):
        user, created = User.objects.get_or_create(
            username=opts["username"],
            defaults={"email": opts["email"], "tenant": None},
        )
        user.set_password(opts["password"])
        user.is_staff = True
        user.is_superuser = True
        user.tenant = None  # tenant-less: sees the platform, not a university
        user.save()
        UserRole.objects.get_or_create(
            user=user, role=Role.PLATFORM_ADMIN, scope=Scope.UNIVERSITY, tenant=None)
        self.stdout.write(self.style.SUCCESS(
            f"Platform owner {'created' if created else 'updated'}: {opts['username']} / {opts['email']}"))
