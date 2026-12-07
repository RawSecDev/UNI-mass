from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken


class SettingsApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_acceptance_demo", single="north")

    def client_for(self, email):
        user = get_user_model().objects.get(email=email)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
        return c, user

    def test_notification_preferences_get_and_patch(self):
        c, _ = self.client_for("faculty1@north.test")
        r = c.get("/api/v1/notifications/preferences/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.data["in_app"])
        r = c.patch("/api/v1/notifications/preferences/", {"email": False, "sms": True}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(r.data["email"])
        self.assertTrue(r.data["sms"])

    def test_change_password_validates_current_and_revokes_refresh(self):
        c, user = self.client_for("faculty1@north.test")
        r = c.post("/api/v1/accounts/change-password/", {"current_password": "wrong", "new_password": "NewPass123"}, format="json")
        self.assertEqual(r.status_code, 400)
        refresh = RefreshToken.for_user(user)
        r = c.post("/api/v1/accounts/change-password/", {"current_password": "Test@12345", "new_password": "NewPass123"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        user.refresh_from_db()
        self.assertTrue(user.check_password("NewPass123"))
        anon = APIClient()
        r = anon.post("/api/v1/auth/token/refresh/", {"refresh": str(refresh)}, format="json")
        self.assertEqual(r.status_code, 401)


    def test_sessions_list_and_revoke_all(self):
        c, user = self.client_for("faculty1@north.test")
        # client_for created one refresh token; it should appear as an active session.
        r = c.get("/api/v1/accounts/sessions/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertGreaterEqual(r.data["count"], 1)
        r = c.post("/api/v1/accounts/sessions/revoke-all/", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        r = c.get("/api/v1/accounts/sessions/")
        self.assertEqual(r.data["count"], 0)

    def test_tenant_admin_settings_and_email_template(self):
        c, _ = self.client_for("admin@north.test")
        r = c.get("/api/v1/settings/tenant/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("branding", r.data["settings"])
        r = c.patch("/api/v1/settings/tenant/", {
            "contact_email": "registrar@north.test",
            "settings": {"branding": {"portal_title": "North Test Portal", "primary_color": "#123456"},
                          "reports": {"default_period_kind": "FISCAL_YEAR"}},
        }, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["tenant"]["contact_email"], "registrar@north.test")
        self.assertEqual(r.data["settings"]["branding"]["portal_title"], "North Test Portal")
        self.assertEqual(r.data["settings"]["reports"]["default_period_kind"], "FISCAL_YEAR")
        r = c.post("/api/v1/settings/email-templates/", {
            "key": "verification_notice", "subject": "Record verified", "body": "Your record was verified.",
        }, format="json")
        self.assertIn(r.status_code, (200, 201), r.content)
        template_id = r.data["id"]
        r = c.patch(f"/api/v1/settings/email-templates/{template_id}/", {"subject": "Updated subject"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["subject"], "Updated subject")


    def test_temporary_test_account_provisioning(self):
        c, _ = self.client_for("admin@north.test")
        r = c.post("/api/v1/people/employees/create_with_account", {
            "full_name": "Quick Test HoD",
            "email": "quick.hod@north.test",
            "password": "Quick@12345",
            "role": "HOD",
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertTrue(r.data["temporary_testing_account"])
        self.assertEqual(r.data["login"]["email"], "quick.hod@north.test")
        self.assertEqual(r.data["login"]["password"], "Quick@12345")
        from apps.accounts.models import Scope, UserRole
        role = UserRole.objects.get(user__email="quick.hod@north.test", role="HOD")
        self.assertEqual(role.scope, Scope.DEPARTMENT)

    def test_test_account_infers_faculty_from_selected_hierarchy_unit(self):
        from apps.org.models import OrgUnit
        unit = OrgUnit.objects.get(code="NIFSAT-GRAIN")
        c, _ = self.client_for("admin@north.test")
        r = c.post("/api/v1/people/employees/create_with_account", {
            "full_name": "Quick Grain Scientist",
            "email": "quick.grain@north.test",
            "role": "FACULTY",
            "org_unit": str(unit.pk),
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(str(r.data["faculty"]), str(unit.faculty_id))
        sciences_faculty_id = str(OrgUnit.objects.get(code="CS").faculty_id)
        mismatch = c.post("/api/v1/people/employees/create_with_account", {
            "full_name": "Mismatch Test",
            "email": "quick.mismatch@north.test",
            "org_unit": str(unit.pk),
            "faculty": sciences_faculty_id,
        }, format="json")
        self.assertEqual(mismatch.status_code, 400)

    def test_faculty_cannot_access_tenant_admin_settings(self):
        c, _ = self.client_for("faculty1@north.test")
        r = c.get("/api/v1/settings/tenant/")
        self.assertEqual(r.status_code, 403)
