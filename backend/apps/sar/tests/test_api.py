"""SAR API tests — scoping, completeness gate, resubmission."""
from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from django.core.management import call_command
from apps.org.models import Campus, Faculty, OrgUnit
from apps.people.models import Employee, Experience, Qualification
from apps.sar.models import EvaluationCycle, SAR, SARStatus

User = get_user_model()


def _user(email):
    return User.objects.create_user(email.split("@")[0], email, "x12345678")


def _employee(user, p_no, dept, fac, complete=True):
    kw = dict(
        p_no=p_no, full_name=f"Test {p_no}", designation="LECTURER",
        appointment_type="BPS_REGULAR", org_unit=dept, faculty=fac,
        official_email=f"{p_no}@t.edu", is_active=True,
    )
    if complete:
        kw.update(date_of_birth=date(1985, 1, 1), cnic="1", cell="0300",
                  bank_account="PK1")
    emp = Employee.objects.create(user=user, **kw)
    if complete:
        Qualification.objects.create(employee=emp, degree="PhD")
        Experience.objects.create(employee=emp, organization="U", post="L")
    return emp


class SARApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_sar2026")
        from apps.forms.models import FormTemplate
        tpl = FormTemplate.objects.get(doc_type="SAR", version=1)
        cls.cycle = EvaluationCycle.objects.create(
            name="T-Cycle", template=tpl,
            period_from="2026-01-01", period_to="2026-12-31", status="OPEN")
        campus = Campus.objects.create(name="C", code="C")
        cls.fac = Faculty.objects.create(name="F", code="F", campus=campus)
        cls.dept = OrgUnit.objects.create(
            name="CS", code="CS", kind="DEPARTMENT", faculty=cls.fac)
        # minimal routing target for submit
        from apps.workflow.models import (
            AssigneeStrategy, RoutingRule, StageAction, WorkflowDefinition,
            WorkflowStage,
        )
        wf = WorkflowDefinition.objects.create(
            name="T chain", doc_type="SAR", version=1)
        WorkflowStage.objects.create(
            definition=wf, key="review", label="Review", order=1, is_final=True,
            assignee_strategy=AssigneeStrategy.ROLE, role="VC",
            allowed_actions=[StageAction.APPROVE])
        RoutingRule.objects.create(doc_type="SAR", definition=wf, priority=1)

    def setUp(self):
        from django.core.cache import cache
        cache.clear()  # isolate throttle state
        self.c = APIClient()

    def _auth(self, email):
        r = self.c.post("/api/v1/auth/token/", {"email": email, "password": "x12345678"},
                        format="json")
        self.c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")

    @staticmethod
    def _fill(sar):
        """One verified pool record so the generated SAR is submittable."""
        from apps.oric.models import Supervision
        Supervision.objects.create(
            employee=sar.employee, student_name="Fixture", level="PHD", role="SUPERVISOR",
            produced=True, defense_date=date(2026, 5, 1), year=2026, status="VERIFIED",
            evidence_url="https://example.edu/evidence.pdf")

    def test_owner_can_fetch_own_sar(self):
        u = _user("a@t.edu")
        emp = _employee(u, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(cycle=self.cycle, employee=emp)
        self._auth("a@t.edu")
        r = self.c.get(f"/api/v1/sar/sars/{sar.pk}/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.data["employee_name"], emp.full_name)

    def test_other_faculty_gets_404(self):
        u1, u2 = _user("a@t.edu"), _user("b@t.edu")
        emp = _employee(u1, "T-A", self.dept, self.fac)
        _employee(u2, "T-B", self.dept, self.fac)
        sar = SAR.objects.create(cycle=self.cycle, employee=emp)
        self._auth("b@t.edu")
        r = self.c.get(f"/api/v1/sar/sars/{sar.pk}/")
        self.assertEqual(r.status_code, 404)

    def test_submit_blocked_when_profile_incomplete(self):
        u = _user("a@t.edu")
        emp = _employee(u, "T-A", self.dept, self.fac, complete=False)
        sar = SAR.objects.create(cycle=self.cycle, employee=emp)
        self._auth("a@t.edu")
        r = self.c.post(f"/api/v1/sar/sars/{sar.pk}/submit")
        self.assertEqual(r.status_code, 400)
        self.assertIn("incomplete", r.data["detail"].lower())
        self.assertIn("cnic", r.data["completeness"]["missing"])

    def test_reopened_sar_resubmits(self):
        u = _user("a@t.edu")
        emp = _employee(u, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(
            cycle=self.cycle, employee=emp, status=SARStatus.REOPENED)
        self._fill(sar)
        self._auth("a@t.edu")
        r = self.c.post(f"/api/v1/sar/sars/{sar.pk}/submit")
        self.assertEqual(r.status_code, 200)
        sar.refresh_from_db()
        self.assertEqual(sar.status, SARStatus.SUBMITTED)

    def test_authority_keeps_access_after_acting(self):
        # owner + a SAR whose workflow has an acted task by the reviewer
        owner = _user("a@t.edu")
        reviewer = _user("rev@t.edu")
        emp = _employee(owner, "T-A", self.dept, self.fac)
        _employee(reviewer, "T-R", self.dept, self.fac)
        sar = SAR.objects.create(
            cycle=self.cycle, employee=emp, status=SARStatus.HOD_REVIEW)
        from apps.workflow.services import act, start_workflow
        inst = start_workflow(sar, owner)
        task = inst.tasks.get()
        task.assignee = reviewer
        task.save(update_fields=["assignee"])
        act(task, reviewer, "APPROVE")   # completes (only stage), task no longer pending
        self._auth("rev@t.edu")
        r = self.c.get(f"/api/v1/sar/sars/{sar.pk}/")
        self.assertEqual(r.status_code, 200)   # still readable after acting

    def test_pen_picture_requires_pending_task(self):
        owner = _user("a@t.edu")
        emp = _employee(owner, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(
            cycle=self.cycle, employee=emp, status=SARStatus.DRAFT)
        self._auth("a@t.edu")
        r = self.c.post(f"/api/v1/sar/sars/{sar.pk}/pen_picture",
                        {"stage_key": "G1", "marks": 4}, format="json")
        self.assertEqual(r.status_code, 403)  # owner can't write own G marks

    def test_empty_sar_cannot_submit(self):
        u = _user("a@t.edu")
        emp = _employee(u, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(cycle=self.cycle, employee=emp)
        self._auth("a@t.edu")
        r = self.c.post(f"/api/v1/sar/sars/{sar.pk}/submit")
        self.assertEqual(r.status_code, 400)
        self.assertIn("empty", r.data["detail"].lower())
        sar.refresh_from_db()
        self.assertEqual(sar.status, SARStatus.DRAFT)

    def test_list_has_no_breakdown_nplus1(self):
        u = _user("a@t.edu")
        emp = _employee(u, "T-A", self.dept, self.fac)
        SAR.objects.create(cycle=self.cycle, employee=emp)
        self._auth("a@t.edu")
        r = self.c.get("/api/v1/sar/sars/")
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.data["results"][0]["breakdown"])
