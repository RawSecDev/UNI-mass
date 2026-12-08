from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from apps.accounts.models import UserRole
from apps.core.models import Tenant

User = get_user_model()
URL = "/api/v1/user-guide/"


def make_user(username, email, tenant=None, role=None, role_tenant="same"):
    user = User.objects.create_user(username, email, "x12345678", tenant=tenant)
    if role:
        UserRole.objects.create(
            user=user,
            role=role,
            tenant=tenant if role_tenant == "same" else role_tenant,
        )
    return user


class UserGuideAccessTest(APITestCase):
    def setUp(self):
        self.tenant = Tenant.objects.create(name="Guide University", code="guide")

    def test_platform_owner_can_read_user_guide(self):
        owner = make_user("guide.owner", "guide-owner@test.dev", None, "PLATFORM_ADMIN", None)
        self.client.force_authenticate(owner)
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res["Cache-Control"], "private, no-store")
        self.assertIn("UNI-MASS local demo users, roles, and workflow guide", res.data["markdown"])
        self.assertIn("admin@uaf.test", res.data["markdown"])

    def test_university_system_admin_can_read_user_guide(self):
        admin = make_user("guide.admin", "admin@guide.test", self.tenant, "ADMIN")
        self.client.force_authenticate(admin)
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 200)
        self.assertIn("UAF login inventory", res.data["markdown"])

    def test_registrar_is_not_treated_as_university_system_admin(self):
        registrar = make_user("guide.registrar", "registrar@guide.test", self.tenant, "REGISTRAR")
        self.client.force_authenticate(registrar)
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 403)

    def test_faculty_is_denied(self):
        faculty = make_user("guide.faculty", "faculty@guide.test", self.tenant, "FACULTY")
        self.client.force_authenticate(faculty)
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 403)

    def test_cross_tenant_admin_role_does_not_grant_access(self):
        other = Tenant.objects.create(name="Other", code="guide-other")
        user = make_user("guide.cross", "cross@guide.test", self.tenant, "ADMIN", other)
        self.client.force_authenticate(user)
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 403)

    def test_tenant_scoped_platform_admin_role_does_not_grant_access(self):
        user = make_user("guide.fakeowner", "fake-owner@guide.test", self.tenant, "PLATFORM_ADMIN")
        self.client.force_authenticate(user)
        res = self.client.get(URL)
        self.assertEqual(res.status_code, 403)

    def test_anonymous_is_denied(self):
        res = self.client.get(URL)
        self.assertIn(res.status_code, (401, 403))
