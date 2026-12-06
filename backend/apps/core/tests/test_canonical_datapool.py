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


    def test_oric_activity_immutability_and_amendment_chain(self):
        from django.contrib.auth import get_user_model
        from django.core.exceptions import ValidationError
        emp = Employee.objects.get(user__email="faculty1@north.test")
        oric = get_user_model().objects.get(email="oric@north.test")
        faculty = emp.user
        with tenant_context(emp.tenant):
            pub = Publication.objects.create(employee=emp, title="Original Verified Work", year=2026, status="CLAIMED")
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(oric).access_token}")
        r = c.post(f"/api/v1/oric/publications/{pub.pk}/verify/")
        self.assertEqual(r.status_code, 200, r.content)
        pub.refresh_from_db()
        self.assertTrue(pub.verified_payload_hash)
        pub.title = "tampered"
        with self.assertRaises(ValidationError):
            pub.save()
        pub.refresh_from_db()

        fc = APIClient()
        fc.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(faculty).access_token}")
        r = fc.post(f"/api/v1/oric/publications/{pub.pk}/amend/")
        self.assertEqual(r.status_code, 201, r.content)
        draft_id = r.data["id"]
        self.assertEqual(r.data["version"], 2)
        r = fc.patch(f"/api/v1/oric/publications/{draft_id}/", {"title": "Corrected Verified Work"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        r = fc.post(f"/api/v1/oric/publications/{draft_id}/submit/")
        self.assertEqual(r.status_code, 200, r.content)
        r = c.post(f"/api/v1/oric/publications/{draft_id}/verify/")
        self.assertEqual(r.status_code, 200, r.content)
        pub.refresh_from_db()
        self.assertEqual(pub.status, "SUPERSEDED")
        self.assertEqual(str(pub.superseded_by_id), draft_id)

    def test_semantic_metrics_count_distinct_shared_verified_works(self):
        from django.contrib.auth import get_user_model
        from apps.datapool.engine import metric_value
        from apps.datapool.models import Metric
        employees = [
            Employee.objects.get(user__email="faculty1@north.test"),
            Employee.objects.get(user__email="faculty2@north.test"),
        ]
        metric = Metric.all_objects.get(tenant=employees[0].tenant, code="verified_publication_count")
        before = metric_value(metric, employees[0].tenant)
        with tenant_context(employees[0].tenant):
            for emp in employees:
                Publication.objects.create(employee=emp, title="Shared DOI Metric Work", doi="10.5555/shared-metric", year=2026, status="VERIFIED")
        after = metric_value(metric, employees[0].tenant)
        self.assertEqual(after - before, 1)


    def test_csv_import_batch_validates_and_commits_publications(self):
        from django.contrib.auth import get_user_model
        from django.core.files.uploadedfile import SimpleUploadedFile
        from apps.datapool.models import Dataset
        emp = Employee.objects.get(user__email="faculty1@north.test")
        user = get_user_model().objects.get(email="oric@north.test")
        dataset = Dataset.all_objects.get(tenant=emp.tenant, code="verified_publications")
        csv_file = SimpleUploadedFile(
            "pubs.csv",
            f"employee_p_no,title,year,doi\n{emp.p_no},Imported Publication,2026,10.5555/imported\n".encode(),
            content_type="text/csv")
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
        r = c.post("/api/v1/datapool/imports/", {"dataset": str(dataset.pk), "file": csv_file})
        self.assertEqual(r.status_code, 201, r.content)
        batch_id = r.data["id"]
        r = c.post(f"/api/v1/datapool/imports/{batch_id}/validate/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["status"], "VALIDATED", r.data)
        r = c.post(f"/api/v1/datapool/imports/{batch_id}/commit/")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["committed_count"], 1, r.data)
        pub = Publication.all_objects.get(tenant=emp.tenant, title="Imported Publication")
        self.assertEqual(pub.source, "IMPORT")
        self.assertEqual(pub.source_ref, batch_id)


    def test_openalex_harvest_imports_draft_with_provenance(self):
        import json
        from unittest.mock import patch
        from django.contrib.auth import get_user_model
        emp = Employee.objects.get(user__email="faculty1@north.test")
        user = get_user_model().objects.get(email="faculty1@north.test")
        payload = {"results": [{
            "id": "https://openalex.org/W123", "title": "OpenAlex Harvested Work",
            "publication_year": 2026, "doi": "https://doi.org/10.5555/openalex",
            "primary_location": {"source": {"display_name": "Journal of Testing", "issn": ["1234-5678"]}},
            "biblio": {"volume": "9", "issue": "2", "first_page": "10", "last_page": "20"},
        }]}
        class FakeResponse:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return json.dumps(payload).encode()
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {RefreshToken.for_user(user).access_token}")
        with patch("urllib.request.urlopen", return_value=FakeResponse()):
            r = c.post("/api/v1/oric/publications/harvest_openalex/", {"orcid": "0000-0002-1825-0097"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.data["created"], 1)
        pub = Publication.all_objects.get(tenant=emp.tenant, title="OpenAlex Harvested Work")
        self.assertEqual(pub.status, "DRAFT")
        self.assertEqual(pub.source, "OPENALEX")
        self.assertEqual(pub.source_ref, "https://openalex.org/W123")
        self.assertEqual(pub.doi, "10.5555/openalex")
