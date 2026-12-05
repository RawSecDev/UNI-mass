"""End-to-end acceptance tests over realistic fabricated multi-tenant data."""
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.models import Tenant
from apps.oric.models import Publication
from apps.sar.models import SAR

User = get_user_model()
PASSWORD = "Test@12345"


def client_for(email):
    user = User.objects.get(email=email)
    token = str(RefreshToken.for_user(user).access_token)
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return c


class AcceptanceFlowTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_acceptance_demo")
        cls.owner = User.objects.create_user(
            "acceptance.owner", "owner@acceptance.test", PASSWORD,
            tenant=None, is_staff=True,
        )
        from apps.accounts.models import Role, Scope, UserRole
        UserRole.objects.create(user=cls.owner, role=Role.PLATFORM_ADMIN, scope=Scope.UNIVERSITY)

    def test_password_login_and_tenant_scoped_identity(self):
        c = APIClient()
        r = c.post("/api/v1/auth/token/", {"email": "faculty1@north.test", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("access", r.data)
        north = client_for("faculty1@north.test")
        south = client_for("faculty1@south.test")
        rn = north.get("/api/v1/people/employees/me/")
        rs = south.get("/api/v1/people/employees/me/")
        self.assertEqual(rn.status_code, 200)
        self.assertEqual(rs.status_code, 200)
        self.assertEqual(rn.data["p_no"], "NORTH-0001")
        self.assertEqual(rs.data["p_no"], "SOUTH-0001")
        self.assertNotEqual(rn.data["id"], rs.data["id"])

    def test_owner_console_endpoints_and_tenant_export_permissions(self):
        owner = client_for("owner@acceptance.test")
        for path in ("/api/v1/platform/tenants/", "/api/v1/platform/staff/"):
            r = owner.get(path)
            self.assertEqual(r.status_code, 200, r.content)
        tenants = owner.get("/api/v1/platform/tenants/").data["results"]
        codes = {t["code"] for t in tenants}
        self.assertIn("north-test", codes)
        self.assertIn("south-test", codes)

        oric = client_for("oric@north.test")
        faculty = client_for("faculty1@north.test")
        for report in ("hes", "qec", "pree", "ripe"):
            r = oric.get(f"/api/v1/reports/tenant/{report}/")
            self.assertEqual(r.status_code, 200, (report, r.content[:300]))
            self.assertTrue(r.content.startswith(b"PK"))
        r = faculty.get("/api/v1/reports/tenant/hes/")
        self.assertEqual(r.status_code, 403)

    def test_cv_preview_pdf_and_word_api_outputs(self):
        c = client_for("faculty1@north.test")
        for fmt in ("academic", "compact", "dossier"):
            for output in ("html", "pdf", "docx"):
                r = c.get(f"/api/v1/people/employees/me/cv/?cv_format={fmt}&output={output}")
                self.assertEqual(r.status_code, 200, (fmt, output, r.content[:300]))
                if output == "html":
                    self.assertIn(b"Dr Ayesha Test", r.content)
                    if fmt == "academic":
                        self.assertIn(b"Test University", r.content)
                elif output == "pdf":
                    self.assertTrue(r.content.startswith(b"%PDF"))
                else:
                    self.assertTrue(r.content.startswith(b"PK"))


    def test_platform_cv_outputs_and_invalid_choice_validation(self):
        owner = client_for("owner@acceptance.test")
        staff = owner.get("/api/v1/platform/staff/").data["results"]
        emp_id = next(x["id"] for x in staff if x["p_no"] == "NORTH-0001")
        for output in ("html", "pdf", "docx"):
            r = owner.get(f"/api/v1/platform/reports/cv/{emp_id}/?cv_format=academic&output={output}")
            self.assertEqual(r.status_code, 200, (output, r.content[:300]))
        for query in ("cv_format=bad&output=pdf", "cv_format=academic&output=bad"):
            r = owner.get(f"/api/v1/platform/reports/cv/{emp_id}/?{query}")
            self.assertEqual(r.status_code, 400)

    def test_oric_claim_verify_flow_and_cross_tenant_negative(self):
        fac = client_for("faculty1@north.test")
        payload = {
            "title": "Acceptance flow publication", "journal": "Acceptance Journal",
            "doi": "10.0000/acceptance-flow-1", "year": 2026,
        }
        r = fac.post("/api/v1/oric/publications/", payload, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        row_id = r.data["id"]
        r = fac.post(f"/api/v1/oric/publications/{row_id}/submit/", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)

        oric = client_for("oric@north.test")
        r = oric.post(f"/api/v1/oric/publications/{row_id}/verify/", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["status"], "VERIFIED")

        south_oric = client_for("oric@south.test")
        rows = south_oric.get("/api/v1/oric/publications/?page_size=100").data["results"]
        self.assertNotIn("10.0000/acceptance-flow-1", [x.get("doi") for x in rows])

    def test_sar_prefill_submit_and_hod_dean_vc_workflow(self):
        fac = client_for("faculty1@north.test")
        sars = fac.get("/api/v1/sar/sars/").data["results"]
        self.assertTrue(sars)
        sar_id = sars[0]["id"]
        r = fac.post(f"/api/v1/sar/sars/{sar_id}/prefill/", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertGreater(r.data["created"] + r.data["updated"], 0)
        r = fac.get(f"/api/v1/sar/sars/{sar_id}/score/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertGreater(float(r.data["grand"]), 0)
        r = fac.post(f"/api/v1/sar/sars/{sar_id}/submit/", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)

        for email, action in (("hod@north.test", "VERIFY"), ("dean@north.test", "VERIFY"), ("vc@north.test", "APPROVE")):
            c = client_for(email)
            inbox = c.get("/api/v1/workflow/inbox/").data["results"]
            tasks = [t for t in inbox if str(t.get("subject_id") or "") == str(sar_id) or str(t.get("instance", {}).get("subject_id") or "") == str(sar_id)]
            if not tasks:
                # serializer shape fallback: match the only SAR task in this isolated test DB cycle
                tasks = [t for t in inbox if "SAR" in str(t)]
            self.assertTrue(tasks, f"no inbox task for {email}: {inbox}")
            task_id = tasks[0]["id"]
            r = c.post(f"/api/v1/workflow/inbox/{task_id}/act/", {"action": action, "comment": "acceptance"}, format="json")
            self.assertEqual(r.status_code, 200, (email, r.content))

        sar = SAR.all_objects.get(pk=sar_id)
        self.assertEqual(sar.status, "LOCKED")
        self.assertIsNotNone(sar.submitted_at)
