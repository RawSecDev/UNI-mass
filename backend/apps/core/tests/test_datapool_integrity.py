"""Regression tests for datapool trust/isolation defects found in the Dec-2026 audit."""
from itertools import pairwise

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.contrib.contenttypes.models import ContentType
from django.test import TestCase, override_settings
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.audit.models import AuditEntry
from apps.audit.services import log
from apps.core.tenancy import tenant_context
from apps.evidence.models import EvidenceLink
from apps.oric.models import Publication, PublicationAuthor

User = get_user_model()


def token(email):
    return str(RefreshToken.for_user(User.objects.get(email=email)).access_token)


def bearer(email):
    c = APIClient()
    c.credentials(HTTP_AUTHORIZATION=f"Bearer {token(email)}")
    return c


class DatapoolIntegrityTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_acceptance_demo")

    def _verified_pub(self):
        return Publication.all_objects.filter(
            employee__user__email="faculty1@north.test", status="VERIFIED").first()

    def test_cookie_authenticated_get_is_tenant_scoped(self):
        c = APIClient()
        c.cookies["unimass_access"] = token("admin@north.test")
        r = c.get("/api/v1/people/employees/?page_size=200")
        self.assertEqual(r.status_code, 200)
        pnos = [e["p_no"] for e in r.data["results"]]
        self.assertTrue(pnos)
        self.assertFalse(any(p.startswith("SOUTH") for p in pnos), pnos)


    def test_login_uses_httponly_cookies_and_refresh_rotation_blacklists_old_token(self):
        c = APIClient()
        r = c.post("/api/v1/auth/token/", {
            "email": "faculty1@north.test", "password": "Test@12345",
        }, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.cookies["unimass_access"]["httponly"])
        self.assertTrue(r.cookies["unimass_refresh"]["httponly"])
        self.assertEqual(r.cookies["unimass_refresh"]["samesite"], "Strict")
        old_refresh = c.cookies["unimass_refresh"].value

        r = c.post("/api/v1/auth/token/refresh/", {}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("access", r.data)
        self.assertNotIn("refresh", r.data)
        self.assertNotEqual(c.cookies["unimass_refresh"].value, old_refresh)

        replay = APIClient()
        replay.cookies["unimass_refresh"] = old_refresh
        r = replay.post("/api/v1/auth/token/refresh/", {}, format="json")
        self.assertEqual(r.status_code, 401)

    def test_logout_blacklists_refresh_cookie(self):
        c = APIClient()
        r = c.post("/api/v1/auth/token/", {
            "email": "faculty2@north.test", "password": "Test@12345",
        }, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        live_refresh = c.cookies["unimass_refresh"].value
        r = c.post("/api/v1/auth/logout/", {}, format="json")
        self.assertEqual(r.status_code, 200)

        replay = APIClient()
        replay.cookies["unimass_refresh"] = live_refresh
        r = replay.post("/api/v1/auth/token/refresh/", {}, format="json")
        self.assertEqual(r.status_code, 401)

    def test_employee_list_masks_sensitive_fields_even_for_hr(self):
        r = bearer("admin@north.test").get("/api/v1/people/employees/")
        row = r.data["results"][0]
        for f in ("cnic", "ntn", "bank_account", "bank_name"):
            self.assertNotIn(f, row)

    def test_owner_cannot_edit_or_delete_verified_record(self):
        pub = self._verified_pub()
        c = bearer("faculty1@north.test")
        r = c.patch(f"/api/v1/oric/publications/{pub.pk}/", {"title": "tampered"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(c.delete(f"/api/v1/oric/publications/{pub.pk}/").status_code, 403)
        pub.refresh_from_db()
        self.assertNotEqual(pub.title, "tampered")

    def test_reject_only_applies_to_claimed_records(self):
        pub = self._verified_pub()
        r = bearer("oric@north.test").post(
            f"/api/v1/oric/publications/{pub.pk}/reject/", {"reason": "x"}, format="json")
        self.assertEqual(r.status_code, 400)
        pub.refresh_from_db()
        self.assertEqual(pub.status, "VERIFIED")


    @override_settings(ALLOW_TEST_PROVISIONING=False)
    def test_flexible_provisioning_is_disabled_in_strict_mode(self):
        r = bearer("admin@north.test").post(
            "/api/v1/people/employees/create_with_account",
            {"full_name": "Strict Mode User"}, format="json")
        self.assertEqual(r.status_code, 403)

    def test_suspended_tenant_blocks_reads_and_writes(self):
        from apps.core.models import Tenant
        tenant = Tenant.objects.get(code="north-test")
        tenant.status = "SUSPENDED"
        tenant.save(update_fields=["status"])
        c = bearer("admin@north.test")
        self.assertEqual(c.get("/api/v1/people/employees/").status_code, 403)
        self.assertEqual(c.post("/api/v1/people/employees/create_with_account", {"full_name": "X"}, format="json").status_code, 403)

    def test_expired_tenant_is_read_only(self):
        from apps.core.models import Tenant
        tenant = Tenant.objects.get(code="north-test")
        tenant.status = "EXPIRED"
        tenant.save(update_fields=["status"])
        c = bearer("admin@north.test")
        self.assertEqual(c.get("/api/v1/people/employees/").status_code, 200)
        r = c.post("/api/v1/people/employees/create_with_account", {"full_name": "X"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertIn("read-only", r.json()["detail"])

    def test_tenant_report_export_writes_sha256_audit_entry(self):
        before = set(AuditEntry.all_objects.filter(action="TENANT_REPORT_EXPORT").values_list("pk", flat=True))
        r = bearer("oric@north.test").get("/api/v1/reports/tenant/hes/")
        self.assertEqual(r.status_code, 200)
        entry = AuditEntry.all_objects.filter(action="TENANT_REPORT_EXPORT").exclude(pk__in=before).first()
        self.assertIsNotNone(entry)
        self.assertEqual(len(entry.after["sha256"]), 64)
        self.assertEqual(entry.after["report"], "hes")
        self.assertGreater(entry.after["bytes"], 1000)

    def test_register_csv_export_escapes_formula_injection(self):
        fac = bearer("faculty1@north.test")
        r = fac.post("/api/v1/oric/publications/", {
            "title": "=HYPERLINK(\"https://evil.test\")", "year": 2026,
        }, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        r = bearer("oric@north.test").get("/api/v1/oric/publications/export/")
        self.assertEqual(r.status_code, 200)
        text = r.content.decode("utf-8")
        self.assertIn("'=HYPERLINK", text)
        self.assertNotIn(",=HYPERLINK", text)

    def test_upload_rejects_content_that_does_not_match_declared_type(self):
        c = bearer("faculty1@north.test")
        blob = SimpleUploadedFile("proof.pdf", b"plain text, not a pdf", content_type="application/pdf")
        r = c.post("/api/v1/evidence/files/upload", {"file": blob}, format="multipart")
        self.assertEqual(r.status_code, 400)
        self.assertIn("does not match", r.data["detail"])

    def test_publication_author_inherits_parent_publication_tenant(self):
        pub = self._verified_pub()
        with tenant_context(pub.tenant):
            author = PublicationAuthor.objects.create(
                publication=pub, name="Co Author", position=2)
        self.assertEqual(author.tenant_id, pub.tenant_id)

    def test_oric_cannot_download_non_oric_personal_evidence(self):
        fac = bearer("faculty1@north.test")
        blob = SimpleUploadedFile("proof.pdf", b"%PDF-test", content_type="application/pdf")
        r = fac.post("/api/v1/evidence/files/upload", {"file": blob}, format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        file_id = r.data["id"]
        pub = self._verified_pub()
        with tenant_context(pub.tenant):
            ct = ContentType.objects.get_for_model(pub.employee.__class__)
            EvidenceLink.objects.create(file_id=file_id, content_type=ct, object_id=str(pub.employee_id), label="personal")
        r = bearer("oric@north.test").get(f"/api/v1/evidence/files/{file_id}/download/")
        self.assertEqual(r.status_code, 404)

    def test_oric_can_download_oric_linked_evidence(self):
        fac = bearer("faculty1@north.test")
        blob = SimpleUploadedFile("proof.pdf", b"%PDF-test", content_type="application/pdf")
        r = fac.post("/api/v1/evidence/files/upload", {"file": blob}, format="multipart")
        self.assertEqual(r.status_code, 201, r.content)
        file_id = r.data["id"]
        pub = self._verified_pub()
        with tenant_context(pub.tenant):
            ct = ContentType.objects.get_for_model(pub.__class__)
            EvidenceLink.objects.create(file_id=file_id, content_type=ct, object_id=str(pub.pk), label="proof")
        r = bearer("oric@north.test").get(f"/api/v1/evidence/files/{file_id}/download/")
        self.assertEqual(r.status_code, 200)

    def test_audit_entries_form_a_linear_chain(self):
        for i in range(4):
            log(None, f"TEST_{i}", "x")
        rows = list(AuditEntry.all_objects.order_by("created_at", "pk"))
        for prev, cur in pairwise(rows):
            self.assertEqual(cur.prev_hash, prev.entry_hash)
        call_command("verify_audit")
