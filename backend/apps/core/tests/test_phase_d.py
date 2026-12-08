"""Regression coverage for the Phase-D hardening/reporting work."""
from datetime import date
from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from openpyxl import load_workbook
from rest_framework.test import APIClient

from apps.core.models import Tenant
from apps.core.reporting import (
    faculty_cv_output_response, faculty_cv_pdf_response, hes_xlsx_response, pree_program_review_response,
    qec_self_assessment_response, ripe_portfolio_response, tts_dossier_response,
)
from apps.core.tenancy import tenant_context
from apps.org.models import AcademicProgram, Campus, Faculty, OrgUnit, TtsEligibilityRule
from apps.oric.models import Publication
from apps.people.models import Employee, Qualification

User = get_user_model()


def make_user(prefix):
    n = User.objects.count() + 1
    return User.objects.create_user(f"{prefix}{n}", f"{prefix}{n}@example.edu", "x12345678")


class TenantIsolationTest(TestCase):
    def test_tenant_manager_hardswiches_rows_by_context(self):
        t1 = Tenant.objects.create(name="One", code="one")
        t2 = Tenant.objects.create(name="Two", code="two")
        u1, u2 = make_user("one"), make_user("two")
        e1 = Employee.objects.create(tenant=t1, user=u1, p_no="1", full_name="One", designation="LECTURER", appointment_type="BPS_REGULAR")
        e2 = Employee.objects.create(tenant=t2, user=u2, p_no="2", full_name="Two", designation="LECTURER", appointment_type="BPS_REGULAR")
        Publication.objects.create(tenant=t1, employee=e1, title="Tenant one paper", year=2026, status="VERIFIED")
        Publication.objects.create(tenant=t2, employee=e2, title="Tenant two paper", year=2026, status="VERIFIED")
        with tenant_context(t1):
            self.assertEqual(list(Publication.objects.values_list("title", flat=True)), ["Tenant one paper"])
            self.assertEqual(list(Employee.objects.values_list("full_name", flat=True)), ["One"])
        with tenant_context(t2):
            self.assertEqual(list(Publication.objects.values_list("title", flat=True)), ["Tenant two paper"])
            self.assertEqual(list(Employee.objects.values_list("full_name", flat=True)), ["Two"])


class ReportingTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.tenant = Tenant.objects.create(name="Report University", code="reportu")
        campus = Campus.objects.create(tenant=cls.tenant, name="Main", code="M")
        cls.fac = Faculty.objects.create(tenant=cls.tenant, name="Sciences", code="SCI", campus=campus)
        cls.dept = OrgUnit.objects.create(tenant=cls.tenant, name="CS", code="CS", kind="DEPARTMENT", faculty=cls.fac)
        cls.program = AcademicProgram.objects.create(
            tenant=cls.tenant, org_unit=cls.dept, name="BS Computer Science", code="BSCS",
            level="BS", mission="Mission", objectives="Objectives")
        u = make_user("report")
        cls.emp = Employee.objects.create(
            tenant=cls.tenant, user=u, p_no="R-1", full_name="Report Faculty", designation="ASST_PROF",
            appointment_type="TTS", org_unit=cls.dept, faculty=cls.fac, gender="MALE",
            cnic="1234567890123", official_email="r@example.edu", cell="03001234567",
            date_of_birth=date(1985, 1, 1), date_of_joining=date(2020, 1, 1), is_active=True)
        Qualification.objects.create(
            tenant=cls.tenant, employee=cls.emp, degree="PhD", degree_type="PHD", field="Computer Science",
            institute="Test University", year=2018, hec_attestation_ref="HEC-1")
        Publication.objects.create(
            tenant=cls.tenant, employee=cls.emp, title="Verified paper", journal="J", year=2026,
            status="VERIFIED", hec_recognized=True)

    def workbook(self, response):
        return load_workbook(BytesIO(response.content), read_only=True)

    def test_hes_workbook_has_exact_detail_sheet_and_validation_sheet(self):
        wb = self.workbook(hes_xlsx_response(self.tenant))
        self.assertIn("Faculty Detail 2023-2025", wb.sheetnames)
        self.assertIn("Validation", wb.sheetnames)
        ws = wb["Validation"]
        self.assertEqual(ws.max_row, 2)
        self.assertEqual(ws.cell(2, 3).value, "OK")
        detail = wb["Faculty Detail 2023-2025"]
        self.assertIn(detail.cell(2, 30).value, ("", None))   # System Comments stays blank when valid
        self.assertIn(detail.cell(2, 32).value, ("", None))   # HEC Comments is never used for validation
        self.assertEqual(detail.cell(2, 33).value, 34)   # field count

    def test_all_tenant_workbook_exports_are_valid_xlsx(self):
        for fn in (qec_self_assessment_response, pree_program_review_response, ripe_portfolio_response):
            with self.subTest(fn=fn.__name__):
                wb = self.workbook(fn(self.tenant))
                self.assertGreaterEqual(len(wb.sheetnames), 2)

    def test_three_cv_formats_generate_pdf(self):
        for fmt in ("academic", "compact", "dossier"):
            with self.subTest(fmt=fmt):
                r = faculty_cv_pdf_response(self.emp, fmt)
                self.assertEqual(r.status_code, 200)
                self.assertTrue(r.content.startswith(b"%PDF"))
                self.assertIn(f"CV-{fmt}", r["Content-Disposition"])


    def test_cv_html_pdf_and_docx_outputs_for_all_formats(self):
        for fmt in ("academic", "compact", "dossier"):
            for output in ("html", "pdf", "docx"):
                with self.subTest(fmt=fmt, output=output):
                    r = faculty_cv_output_response(self.emp, fmt, output)
                    self.assertEqual(r.status_code, 200)
                    if output == "html":
                        self.assertIn(b"<", r.content[:100])
                    elif output == "pdf":
                        self.assertTrue(r.content.startswith(b"%PDF"))
                    else:
                        self.assertTrue(r.content.startswith(b"PK"))

    def test_tts_dossier_uses_tenant_configured_rule(self):
        TtsEligibilityRule.objects.create(
            tenant=self.tenant, designation="ASST_PROF", min_hec_publications=1,
            min_last5_publications=1, active=True)
        r = tts_dossier_response(self.emp)
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.content.startswith(b"%PDF"))


class OrgConfigApiTest(TestCase):
    def test_org_config_write_requires_admin_or_registrar(self):
        tenant = Tenant.objects.create(name="Perm U", code="permu")
        campus = Campus.objects.create(tenant=tenant, name="Main", code="M")
        fac = Faculty.objects.create(tenant=tenant, name="F", code="F", campus=campus)
        dept = OrgUnit.objects.create(tenant=tenant, name="D", code="D", kind="DEPARTMENT", faculty=fac)
        normal = make_user("normal")
        staff = make_user("staff")
        from apps.accounts.models import UserRole
        UserRole.objects.create(user=staff, role="ADMIN")
        c = APIClient()
        c.force_authenticate(normal)
        r = c.post("/api/v1/org/programs", {"org_unit": str(dept.id), "name": "BS X", "code": "BSX", "level": "BS"}, format="json")
        self.assertEqual(r.status_code, 403)
        c.force_authenticate(staff)
        r = c.post("/api/v1/org/programs", {"org_unit": str(dept.id), "name": "BS X", "code": "BSX", "level": "BS"}, format="json")
        self.assertEqual(r.status_code, 201)


class EvidenceApiTest(TestCase):
    def test_private_upload_can_link_to_owned_activity_record(self):
        u = make_user("evidence")
        emp = Employee.objects.create(user=u, p_no="E-1", full_name="Evidence User", designation="LECTURER", appointment_type="BPS_REGULAR")
        pub = Publication.objects.create(employee=emp, title="Evidence paper", year=2026)
        c = APIClient()
        c.force_authenticate(u)
        blob = SimpleUploadedFile("proof.pdf", b"%PDF-test", content_type="application/pdf")
        r = c.post("/api/v1/evidence/files/upload", {"file": blob}, format="multipart")
        self.assertEqual(r.status_code, 201)
        file_id = r.data["id"]
        r = c.post(f"/api/v1/evidence/files/{file_id}/link", {"model": "publication", "object_id": str(pub.id), "label": "proof"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["links"][0]["object_id"], str(pub.id))
