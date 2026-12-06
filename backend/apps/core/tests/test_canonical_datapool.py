from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core.models import ReportingPeriod, Term, Vocabulary
from apps.core.tenancy import tenant_context
from apps.oric.models import CanonicalWork, Publication, ResearchGrant, WorkClaim
from apps.people.models import Employee, ProfileVerificationStatus, Qualification


class CanonicalDatapoolTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_acceptance_demo", single="north")

    def test_periods_and_vocabularies_are_seeded_per_tenant(self):
        self.assertTrue(ReportingPeriod.objects.filter(kind="ACADEMIC_YEAR", is_current=True).exists())
        self.assertTrue(Vocabulary.objects.filter(code="degree_type").exists())
        self.assertTrue(Term.objects.filter(vocabulary__code="publication_type", code="JOURNAL_IF").exists())

    def test_verified_profile_record_is_immutable_and_amendment_is_draft(self):
        emp = Employee.objects.get(user__email="faculty1@north.test")
        with tenant_context(emp.tenant):
            q = Qualification.objects.create(employee=emp, degree="PhD Computer Science", degree_type="PHD", year=2020)
            q.verify(emp.user)
        q.degree = "Tampered degree"
        with self.assertRaises(ValidationError):
            q.save()
        amendment = q.amendment()
        self.assertEqual(amendment.status, ProfileVerificationStatus.DRAFT)
        self.assertEqual(amendment.supersedes, q)
        self.assertTrue(amendment._state.adding)

    def test_duplicate_publication_dois_become_one_canonical_work_with_two_claims(self):
        emp1 = Employee.objects.get(user__email="faculty1@north.test")
        emp2 = Employee.objects.get(user__email="faculty2@north.test")
        with tenant_context(emp1.tenant):
            Publication.objects.create(employee=emp1, title="Shared Test Work", doi="10.test/shared", year=2026)
            Publication.objects.create(employee=emp2, title="Shared Test Work", doi="10.test/shared", year=2026)
            work = CanonicalWork.objects.get(kind="PUBLICATION", doi="10.test/shared")
            self.assertEqual(CanonicalWork.objects.filter(kind="PUBLICATION", doi="10.test/shared").count(), 1)
            self.assertEqual(WorkClaim.objects.filter(work=work).count(), 2)
            self.assertTrue(all(p.reporting_period is not None for p in Publication.objects.filter(doi="10.test/shared")))

    def test_duplicate_grant_numbers_become_one_canonical_work_with_two_claims(self):
        emp1 = Employee.objects.get(user__email="faculty1@north.test")
        emp2 = Employee.objects.get(user__email="faculty2@north.test")
        with tenant_context(emp1.tenant):
            ResearchGrant.objects.create(employee=emp1, title="Shared Grant", grant_number="G-1", year=2026)
            ResearchGrant.objects.create(employee=emp2, title="Shared Grant", grant_number="G-1", year=2026)
            work = CanonicalWork.objects.get(kind="GRANT", grant_number="G-1")
            self.assertEqual(WorkClaim.objects.filter(work=work).count(), 2)


    def test_profile_record_lifecycle_endpoint_verify_and_amend(self):
        emp = Employee.objects.get(user__email="faculty1@north.test")
        from django.contrib.auth import get_user_model
        admin_user = get_user_model().objects.get(email="admin@north.test")
        with tenant_context(emp.tenant):
            q = Qualification.objects.create(employee=emp, degree="MS Computer Science", degree_type="MS", year=2018)
        user = admin_user
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
        r = c.post(f"/api/v1/people/profile-records/qualifications/{q.pk}/", {"action": "verify"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        q.refresh_from_db()
        self.assertEqual(q.status, ProfileVerificationStatus.VERIFIED)
        r = c.post(f"/api/v1/people/profile-records/qualifications/{q.pk}/", {"action": "amend"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        q.refresh_from_db()
        self.assertEqual(q.status, ProfileVerificationStatus.SUPERSEDED)
        self.assertEqual(str(q.superseded_by_id), r.data["id"])


    def test_semantic_metric_engine_counts_verified_publications(self):
        from apps.datapool.engine import metric_value, run_template
        from apps.datapool.models import Metric, ReportTemplate
        emp = Employee.objects.get(user__email="faculty1@north.test")
        metric = Metric.all_objects.get(tenant=emp.tenant, code="verified_publication_count")
        expected = Publication.all_objects.filter(tenant=emp.tenant, status="VERIFIED").count()
        self.assertEqual(metric_value(metric, emp.tenant), expected)
        tpl = ReportTemplate.all_objects.get(tenant=emp.tenant, code="ORIC_RESEARCH_SUMMARY")
        result = run_template(tpl, emp.tenant)
        self.assertEqual(result["sections"][0]["metrics"]["publications"], expected)
        self.assertIn("grants", result["sections"][0]["metrics"])


    def test_report_run_executes_and_downloads_private_artifact(self):
        from django.contrib.auth import get_user_model
        from apps.datapool.models import ReportRun, ReportTemplate
        emp = Employee.objects.get(user__email="faculty1@north.test")
        user = get_user_model().objects.get(email="oric@north.test")
        tpl = ReportTemplate.all_objects.get(tenant=emp.tenant, code="ORIC_RESEARCH_SUMMARY")
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
        r = c.post("/api/v1/datapool/runs/", {"template": str(tpl.pk)}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        run = ReportRun.all_objects.get(pk=r.data["id"])
        self.assertEqual(run.status, "DONE", run.error)
        self.assertTrue(run.artifact)
        self.assertEqual(len(run.artifact_sha256), 64)
        r = c.get(f"/api/v1/datapool/runs/{run.pk}/download/")
        self.assertEqual(r.status_code, 200)


    def test_quality_readiness_detects_missing_verified_evidence(self):
        from django.contrib.auth import get_user_model
        emp = Employee.objects.get(user__email="faculty1@north.test")
        with tenant_context(emp.tenant):
            Publication.objects.create(employee=emp, title="No Evidence Quality Test", year=2026,
                                       status="VERIFIED", evidence_url="")
        user = get_user_model().objects.get(email="oric@north.test")
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
        r = c.get("/api/v1/datapool/quality/")
        self.assertEqual(r.status_code, 200, r.content)
        matches = [x for x in r.data["rows"] if x["rule"] == "publication_evidence_required"]
        self.assertTrue(matches)
        self.assertGreaterEqual(r.data["blockers"], 1)
        self.assertLess(r.data["readiness"], 100)
