"""SAR-2026 proforma fidelity regression tests (multi-reports.md Part II)."""
from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from apps.forms.models import FormParameter, FormTemplate
from apps.org.models import AdminAssignment, Campus, Faculty, OrgUnit, Post, PostKind, AuthorityAssignment
from apps.oric.models import (
    OutreachActivity, Patent, Publication, ResearchGrant, Startup, Supervision,
    Technology, TeachingAssignment,
)
from apps.people.models import Designation, Employee
from apps.sar.engine import current_designation_year, prefill_sar, resolve_activity, score_sar
from apps.sar.models import EvaluationCycle, SAR, SARValue

User = get_user_model()


def user():
    n = User.objects.count() + 1
    return User.objects.create_user(f"fid{n}", f"fid{n}@t.edu", "x12345678")


class FidelityTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_sar2026")
        cls.tpl = FormTemplate.objects.get(doc_type="SAR", version=1)
        cls.cycle = EvaluationCycle.objects.create(
            name="Fidelity 2026", template=cls.tpl,
            period_from=date(2026, 1, 1), period_to=date(2026, 12, 31), status="OPEN")
        campus = Campus.objects.create(name="C", code="C")
        cls.fac = Faculty.objects.create(name="F", code="F", campus=campus)
        cls.dept = OrgUnit.objects.create(name="CS", code="CS", kind="DEPARTMENT", faculty=cls.fac)

    def emp(self, designation="ASST_PROF", entry=None):
        u = user()
        return Employee.objects.create(
            user=u, p_no=f"F-{Employee.objects.count():04d}", full_name="Fixture Faculty",
            designation=designation, appointment_type="BPS_REGULAR", org_unit=self.dept,
            faculty=self.fac, entry_current_designation=entry,
        )

    def spec(self, key):
        return FormParameter.objects.get(section__template=self.tpl, key=key).source_spec

    def sar(self, emp):
        return SAR.objects.create(cycle=self.cycle, employee=emp)

    def test_a1_course_file_marks_are_authority_sourced(self):
        for key in ("a1_lms", "a1_obe_file", "a1_clo", "a1_benchmark", "a1_activity_learning", "a1_student_eval"):
            p = FormParameter.objects.get(section__template=self.tpl, key=key)
            self.assertEqual(p.data_source, "AUTHORITY")
            self.assertEqual(p.verifier_role, "HOD")

    def test_phd_ongoing_requires_comprehensive_gate(self):
        e = self.emp()
        shallow = Supervision.objects.create(
            employee=e, student_name="A", level="PHD", role="SUPERVISOR", produced=False,
            stage="SYNOPSIS", year=2026, status="VERIFIED")
        self.assertNotIn(shallow, resolve_activity(e, self.spec("a2_phd_on_sup"), 2026))
        shallow.comprehensive_date = date(2026, 3, 1)
        shallow.save()
        self.assertIn(shallow, resolve_activity(e, self.spec("a2_phd_on_sup"), 2026))

    def test_produced_thesis_requires_defense_gate(self):
        e = self.emp()
        row = Supervision.objects.create(
            employee=e, student_name="A", level="MS", role="SUPERVISOR", produced=True,
            stage="WRITING", year=2026, status="VERIFIED")
        self.assertNotIn(row, resolve_activity(e, self.spec("a2_ms_prod_sup_plain"), 2026))
        row.defense_date = date(2026, 8, 1)
        row.save()
        self.assertIn(row, resolve_activity(e, self.spec("a2_ms_prod_sup_plain"), 2026))

    def test_ms_25_requires_verified_issn_article_and_blocks_d_reclaim(self):
        e = self.emp()
        article = Publication.objects.create(
            employee=e, title="Student article", year=2026, status="VERIFIED",
            issn="1234-5678", impact_factor=Decimal("4.5"), author_position="first")
        row = Supervision.objects.create(
            employee=e, student_name="A", level="MS", role="SUPERVISOR", produced=True,
            student_published_article=True, student_article=article,
            defense_date=date(2026, 5, 1), year=2026, status="VERIFIED")
        self.assertIn(row, resolve_activity(e, self.spec("a2_ms_prod_sup_pub"), 2026))
        self.assertIn(article, resolve_activity(e, self.spec("d1_if4_lead"), 2026))
        article.claimed_in_a2 = True
        article.save(update_fields=["claimed_in_a2"])
        self.assertNotIn(article, resolve_activity(e, self.spec("d1_if4_lead"), 2026))

    def test_books_and_popular_records_require_identifiers_and_are_activity_rows(self):
        e = self.emp()
        book = Publication.objects.create(
            employee=e, title="Book", pub_type="BOOK", foreign_publisher=True,
            year=2026, status="VERIFIED", author_position="first")
        self.assertNotIn(book, resolve_activity(e, self.spec("d7_book_foreign"), 2026))
        book.isbn = "978-1"
        book.save(update_fields=["isbn"])
        self.assertIn(book, resolve_activity(e, self.spec("d7_book_foreign"), 2026))
        popular = Publication.objects.create(
            employee=e, title="Op-ed", pub_type="POPULAR", year=2026,
            status="VERIFIED", author_position="first")
        self.assertIn(popular, resolve_activity(e, self.spec("d5_popular_lead"), 2026))

    def test_outreach_scope_is_derived_from_speaker_counts(self):
        e = self.emp()
        row = OutreachActivity.objects.create(
            employee=e, kind="conference", title="Conf", role="organizer", days=2,
            foreign_speakers=2, national_speakers=3, date=date(2026, 4, 1), status="VERIFIED")
        self.assertFalse(row.international)   # 2-day events need 3 foreign speakers
        self.assertTrue(row.national)         # 3 outside-university national speakers
        row.foreign_speakers = 3
        row.save()
        self.assertTrue(row.international)
        self.assertFalse(row.national)

    def test_consultancy_startup_and_identifier_gates(self):
        e = self.emp()
        startup = Startup.objects.create(
            employee=e, name="S", role="FOUNDER", turnover_million=Decimal("0.30"),
            year=2026, status="VERIFIED")
        self.assertNotIn(startup, resolve_activity(e, self.spec("c1_startup_lead"), 2026))
        startup.evidence_url = "https://example.com/turnover"
        startup.save(update_fields=["evidence_url"])
        self.assertIn(startup, resolve_activity(e, self.spec("c1_startup_lead"), 2026))

        patent = Patent.objects.create(
            employee=e, title="P", certified=True, is_main_filer=True,
            year=2026, status="VERIFIED")
        self.assertNotIn(patent, resolve_activity(e, self.spec("c4_certified_ip"), 2026))
        patent.application_number = "PK-123"
        patent.certifying_body = "IPO Pakistan"
        patent.save(update_fields=["application_number", "certifying_body"])
        self.assertIn(patent, resolve_activity(e, self.spec("c4_certified_ip"), 2026))

        ncbi = Technology.objects.create(
            employee=e, title="strain", kind="ncbi", year=2026, status="VERIFIED")
        self.assertNotIn(ncbi, resolve_activity(e, self.spec("c6_ncbi"), 2026))
        ncbi.ncbi_accession = "NZ_ABCD"
        ncbi.save(update_fields=["ncbi_accession"])
        self.assertIn(ncbi, resolve_activity(e, self.spec("c6_ncbi"), 2026))

    def test_training_requires_approval_and_record_evidence(self):
        e = self.emp()
        row = OutreachActivity.objects.create(
            employee=e, kind="training", title="Field day", approval_ref="UAF-1",
            date=date(2026, 4, 1), status="VERIFIED")
        self.assertNotIn(row, resolve_activity(e, self.spec("e8_trainings"), 2026))
        row.evidence_url = "https://example.com/report"
        row.save(update_fields=["evidence_url"])
        self.assertIn(row, resolve_activity(e, self.spec("e8_trainings"), 2026))

    def test_pi_copi_overlap_and_duplicate_grant_numbers_do_not_double_count(self):
        e = self.emp()
        ResearchGrant.objects.create(
            employee=e, title="PI", role="PI", grant_number="G-1", amount_million=1,
            status_year="EARNED", year=2026, status="VERIFIED")
        copi = ResearchGrant.objects.create(
            employee=e, title="CoPI", role="CO_PI", grant_number="G-1", amount_million=1,
            status_year="EARNED", year=2026, status="VERIFIED")
        self.assertNotIn(copi, resolve_activity(e, self.spec("b2_copi_funding"), 2026))
        ResearchGrant.objects.create(
            employee=e, title="Duplicate PI", role="PI", grant_number="G-1", amount_million=1,
            status_year="EARNED", year=2026, status="VERIFIED")
        self.assertEqual(len(resolve_activity(e, self.spec("b1_pi_funding"), 2026)), 1)

    def test_f2_f3_duration_gates(self):
        e = self.emp()
        short = AdminAssignment.objects.create(
            employee=e, title="Warden", tier=6, months=6, year=2026, status="VERIFIED")
        self.assertNotIn(short, resolve_activity(e, self.spec("f2_principal_officer"), 2026))
        short.months = 7
        short.save(update_fields=["months"])
        self.assertIn(short, resolve_activity(e, self.spec("f2_principal_officer"), 2026))
        dept = AdminAssignment.objects.create(
            employee=e, title="OBE convener", tier=2, dept_level=True, months=7,
            year=2026, status="VERIFIED")
        self.assertNotIn(dept, resolve_activity(e, self.spec("f3_dept_assignment"), 2026))

    def test_current_designation_year_prefers_explicit_entry_date(self):
        e = self.emp(entry=date(2025, 6, 1))
        self.assertEqual(current_designation_year(e, as_of=date(2026, 12, 31)), 2)

    def test_fyp_alternate_formula_uses_department_teacher_student_ratio(self):
        e = self.emp()
        other = self.emp()
        TeachingAssignment.objects.create(
            employee=other, course_code="BS101", course_title="BS class", level="BS",
            enrollment=10, credit_hours=3, year=2026, status="VERIFIED")
        sar = self.sar(e)
        p = FormParameter.objects.get(section__template=self.tpl, key="a2_fyp")
        SARValue.objects.create(sar=sar, parameter=p, number=2)
        b = score_sar(sar)
        # two teachers / ten BS students × 15 = weight 3 per FYP; 2 FYPs = 6
        self.assertEqual(b["context"]["fyp_weight"], 3.0)
        self.assertEqual(b["params"]["a2_fyp"]["claimed"], 6.0)

    def test_proportionate_category_a_when_only_supervision_is_available(self):
        e = self.emp(designation=Designation.LECTURER, entry=date(2025, 1, 1))
        Supervision.objects.create(
            employee=e, student_name="A", level="PHD", role="SUPERVISOR", produced=True,
            defense_date=date(2026, 3, 1), year=2026, status="VERIFIED")
        sar = self.sar(e)
        p = FormParameter.objects.get(section__template=self.tpl, key="a2_phd_prod_sup")
        SARValue.objects.create(sar=sar, parameter=p, number=1)
        b = score_sar(sar)
        self.assertTrue(b["sections"]["A"].get("proportionate"))
        self.assertAlmostEqual(b["sections"]["A"]["claimed"], 4 * 40 / 15, places=2)

    def test_hod_can_award_a1_marks_at_hod_desk(self):
        from apps.workflow.models import AssigneeStrategy, RoutingRule, StageAction, WorkflowDefinition, WorkflowStage
        from apps.workflow.services import start_workflow
        hod_user = user()
        post = Post.objects.create(title="Chair", kind=PostKind.HOD, org_unit=self.dept)
        AuthorityAssignment.objects.create(user=hod_user, post=post, start_date=date(2020, 1, 1))
        wf = WorkflowDefinition.objects.create(name="fid-chain", doc_type="SAR", version=88)
        WorkflowStage.objects.create(
            definition=wf, key="hod_review", label="HoD", order=1, is_final=True,
            assignee_strategy=AssigneeStrategy.AUTHORITY_OF_ORG, post_kind=PostKind.HOD,
            allowed_actions=[StageAction.VERIFY], status_hint="HOD_REVIEW")
        RoutingRule.objects.create(doc_type="SAR", definition=wf, priority=1)
        e = self.emp()
        sar = self.sar(e)
        inst = start_workflow(sar, e.user)
        self.assertEqual(inst.tasks.get().assignee, hod_user)
        c = APIClient()
        r = c.post("/api/v1/auth/token/", {"email": hod_user.email, "password": "x12345678"}, format="json")
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")
        p = FormParameter.objects.get(section__template=self.tpl, key="a1_lms")
        r = c.post(f"/api/v1/sar/sars/{sar.pk}/save_verified", {
            "values": [{"parameter": str(p.id), "verified_score": "1"}]}, format="json")
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(sar.values.get(parameter=p).verified_score, Decimal("1.00"))
