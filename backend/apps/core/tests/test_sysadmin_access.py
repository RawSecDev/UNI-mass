from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from apps.accounts.models import UserRole
from apps.accounts.permissions import is_platform_admin, is_tenant_admin
from apps.core.models import Tenant

User = get_user_model()


class SysadminAccessTest(TestCase):
    def test_platform_superuser_can_access_sysadmin(self):
        owner = User.objects.create_user(
            "owner", "owner@test.dev", "x12345678",
            tenant=None, is_staff=True, is_superuser=True,
        )
        UserRole.objects.create(user=owner, role="PLATFORM_ADMIN", tenant=None)
        self.client.force_login(owner)
        response = self.client.get("/sysadmin/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "UNI-MASS platform administration")

    def test_platform_staff_without_superuser_is_denied(self):
        staff = User.objects.create_user(
            "support", "support@test.dev", "x12345678",
            tenant=None, is_staff=True, is_superuser=False,
        )
        self.client.force_login(staff)
        response = self.client.get("/sysadmin/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/sysadmin/login/", response.url)

    def test_platform_superuser_without_platform_role_is_denied(self):
        superuser = User.objects.create_user(
            "root", "root@test.dev", "x12345678",
            tenant=None, is_staff=True, is_superuser=True,
        )
        self.client.force_login(superuser)
        response = self.client.get("/sysadmin/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/sysadmin/login/", response.url)

    def test_legacy_tenant_staff_is_denied(self):
        tenant = Tenant.objects.create(name="Tenant", code="tenant")
        tenant_admin = User.objects.create_user(
            "tenant.admin", "admin@tenant.test", "x12345678",
            tenant=tenant, is_staff=True, is_superuser=False,
        )
        self.client.force_login(tenant_admin)
        response = self.client.get("/sysadmin/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/sysadmin/login/", response.url)

    def test_tenant_superuser_is_denied(self):
        tenant = Tenant.objects.create(name="Tenant", code="tenant")
        tenant_superuser = User.objects.create_user(
            "tenant.root", "root@tenant.test", "x12345678",
            tenant=tenant, is_staff=True, is_superuser=True,
        )
        self.client.force_login(tenant_superuser)
        response = self.client.get("/sysadmin/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/sysadmin/login/", response.url)


    def test_tenant_admin_role_must_match_the_users_tenant(self):
        own = Tenant.objects.create(name="Own", code="own")
        other = Tenant.objects.create(name="Other", code="other")
        user = User.objects.create_user(
            "tenant.user", "user@tenant.test", "x12345678", tenant=own,
        )
        role = UserRole.objects.create(user=user, role="ADMIN", tenant=other)
        self.assertFalse(is_tenant_admin(user))
        role.tenant = own
        role.save(update_fields=["tenant"])
        self.assertTrue(is_tenant_admin(user))


    def test_platform_admin_role_must_be_tenantless(self):
        platform_user = User.objects.create_user(
            "platform.user", "platform@test.dev", "x12345678", tenant=None,
        )
        UserRole.objects.create(user=platform_user, role="PLATFORM_ADMIN", tenant=None)
        self.assertTrue(is_platform_admin(platform_user))

        tenant = Tenant.objects.create(name="Tenant", code="tenant-platform-role")
        tenant_user = User.objects.create_user(
            "tenant.platform", "platform@tenant.test", "x12345678", tenant=tenant,
        )
        UserRole.objects.create(user=tenant_user, role="PLATFORM_ADMIN", tenant=tenant)
        self.assertFalse(is_platform_admin(tenant_user))

    def test_superuser_alone_is_not_platform_admin(self):
        superuser = User.objects.create_user(
            "root.only", "root-only@test.dev", "x12345678",
            tenant=None, is_staff=True, is_superuser=True,
        )
        self.assertFalse(is_platform_admin(superuser))

    def test_uaf_seed_does_not_create_django_staff_or_superusers(self):
        call_command("seed_uaf_demo")
        tenant_users = User.objects.filter(tenant__code="uaf")
        self.assertEqual(tenant_users.filter(is_staff=True).count(), 0)
        self.assertEqual(tenant_users.filter(is_superuser=True).count(), 0)
