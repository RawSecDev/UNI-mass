"""Regression tests for the 2026-11-24 engineering audit fixes (§9.A/B/C)."""
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import UserRole
from apps.org.models import (
    AuthorityAssignment, Campus, Delegation, Faculty, OrgUnit, Post, PostKind,
)
from apps.people.models import Employee, Experience, Qualification
from apps.sar import engine
from apps.sar.models import EvaluationCycle, SAR, SARStatus, SARValue
from apps.workflow.models import (
    AssigneeStrategy, RoutingRule, StageAction, TaskStatus, WorkflowDefinition,
    WorkflowStage,
)
from apps.workflow.services import start_workflow

User = get_user_model()


def _user(email, staff=False):
    u = User.objects.create_user(email.split("@")[0], email, "x12345678")
    if staff:
        UserRole.objects.create(user=u, role="ADMIN")
    return u


def _employee(user, p_no, dept, fac):
    emp = Employee.objects.create(
        user=user, p_no=p_no, full_name=f"Test {p_no}", designation="LECTURER",
        appointment_type="BPS_REGULAR", org_unit=dept, faculty=fac,
        official_email=f"{p_no}@t.edu", is_active=True,
        date_of_birth=date(1985, 1, 1), cnic="1", cell="0300", bank_account="PK1")
    Qualification.objects.create(employee=emp, degree="PhD")
    Experience.objects.create(employee=emp, organization="U", post="L")
    return emp


class AuditFixTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_sar2026")
        from apps.forms.models import FormTemplate
        tpl = FormTemplate.objects.get(doc_type="SAR", version=1)
        cls.cycle = EvaluationCycle.objects.create(
            name="T-Cycle", template=tpl,
            period_from=date(2026, 1, 1), period_to=date(2026, 12, 31),
            status="OPEN")
        campus = Campus.objects.create(name="C", code="C")
        cls.fac = Faculty.objects.create(name="F", code="F", campus=campus)
        cls.fac2 = Faculty.objects.create(name="F2", code="F2", campus=campus)
        cls.dept = OrgUnit.objects.create(
            name="CS", code="CS", kind="DEPARTMENT", faculty=cls.fac)
        cls.dept2 = OrgUnit.objects.create(
            name="M", code="M", kind="DEPARTMENT", faculty=cls.fac2)

        cls.admin = _user("admin@t.edu", staff=True)
        cls.hod = _user("hod@t.edu")
        hod_post = Post.objects.create(
            title="Chair", kind=PostKind.HOD, org_unit=cls.dept)
        AuthorityAssignment.objects.create(
            user=cls.hod, post=hod_post, start_date=date(2020, 1, 1))

        wf = WorkflowDefinition.objects.create(
            name="T chain", doc_type="SAR", version=7)
        WorkflowStage.objects.create(
            definition=wf, key="hod_review", label="HoD", order=1,
            assignee_strategy=AssigneeStrategy.AUTHORITY_OF_ORG,
            post_kind=PostKind.HOD,
            allowed_actions=[StageAction.VERIFY, StageAction.RETURN],
            status_hint="HOD_REVIEW")
        WorkflowStage.objects.create(
            definition=wf, key="final", label="Final", order=2, is_final=True,
            assignee_strategy=AssigneeStrategy.ROLE, role="VC",
            allowed_actions=[StageAction.APPROVE], status_hint="VC_REVIEW")
        RoutingRule.objects.create(doc_type="SAR", definition=wf, priority=1)

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.c = APIClient()

    def _auth(self, email):
        r = self.c.post("/api/v1/auth/token/",
                        {"email": email, "password": "x12345678"}, format="json")
        self.c.credentials(HTTP_AUTHORIZATION=f"Bearer {r.data['access']}")

    # --- fix 1: ?all=1 jurisdiction scoping ------------------------------

    def test_all_param_denied_for_regular_faculty(self):
        u1, u2 = _user("a@t.edu"), _user("b@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        _employee(u2, "T-B", self.dept, self.fac)
        SAR.objects.create(cycle=self.cycle, employee=e1)
        self._auth("b@t.edu")
        r = self.c.get("/api/v1/sar/sars/?all=1")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(len(r.data["results"]), 0)  # sees only own (none)

    def test_all_param_dean_scoped_to_own_faculty(self):
        u1, dean, u3 = _user("a@t.edu"), _user("d@t.edu"), _user("c@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        _employee(dean, "T-D", self.dept, self.fac)
        e3 = _employee(u3, "T-C", self.dept2, self.fac2)
        UserRole.objects.create(user=dean, role="DEAN")
        SAR.objects.create(cycle=self.cycle, employee=e1)
        SAR.objects.create(cycle=self.cycle, employee=e3)
        self._auth("d@t.edu")
        r = self.c.get("/api/v1/sar/sars/?all=1")
        p_nos = {x["p_no"] for x in r.data["results"]}
        self.assertIn("T-A", p_nos)          # own faculty
        self.assertNotIn("T-C", p_nos)       # other faculty — not visible

    def test_all_param_vc_sees_university_wide(self):
        u1, vc = _user("a@t.edu"), _user("v@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        _employee(vc, "T-V", self.dept2, self.fac2)
        UserRole.objects.create(user=vc, role="VC")
        SAR.objects.create(cycle=self.cycle, employee=e1)
        self._auth("v@t.edu")
        r = self.c.get("/api/v1/sar/sars/?all=1")
        self.assertIn("T-A", {x["p_no"] for x in r.data["results"]})

    # --- fix 2: resubmit cancels stale pending tasks ---------------------

    def test_resubmit_cancels_stale_pending_task(self):
        u = _user("a@t.edu")
        emp = _employee(u, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(
            cycle=self.cycle, employee=emp, status=SARStatus.RETURNED)
        inst = start_workflow(sar, u)   # old instance left with a pending task
        stale = inst.tasks.get()
        sar.status = SARStatus.RETURNED  # status_hint advanced it; restore
        sar.save(update_fields=["status"])
        from apps.oric.models import Supervision
        Supervision.objects.create(
            employee=emp, student_name="Fixture", level="PHD", role="SUPERVISOR",
            produced=True, defense_date=date(2026, 5, 1), year=2026, status="VERIFIED",
            evidence_url="https://example.edu/evidence.pdf")
        self._auth("a@t.edu")
        r = self.c.post(f"/api/v1/sar/sars/{sar.pk}/submit")
        self.assertEqual(r.status_code, 200)
        stale.refresh_from_db()
        self.assertEqual(stale.status, TaskStatus.CANCELLED)
        from apps.workflow.models import WorkflowTask
        pend = WorkflowTask.objects.filter(
            status=TaskStatus.PENDING,
            instance__subject_type__model="sar",
            instance__subject_id=str(sar.pk))
        self.assertEqual(pend.count(), 1)  # only the fresh task

    # --- fix 3: vacant post → admin desk fallback -------------------------

    def test_vacant_post_parks_on_admin_desk(self):
        u = _user("a@t.edu")
        emp = _employee(u, "T-A", self.dept2, self.fac2)  # dept2: no HoD post
        sar = SAR.objects.create(cycle=self.cycle, employee=emp)
        inst = start_workflow(sar, u)
        task = inst.tasks.get()
        self.assertIsNotNone(task.assignee)          # never an invisible task
        self.assertTrue(task.assignee.roles.filter(role="ADMIN").exists())

    # --- fix 4: subject can never hold their own verification task --------

    def test_subject_never_self_assigned(self):
        u = _user("a@t.edu")
        emp = _employee(u, "T-A", self.dept, self.fac)
        # employee is the ONLY holder of the dept HoD post — resolution must
        # skip them and park on the admin desk instead of self-assigning
        post = Post.objects.get(kind=PostKind.HOD, org_unit=self.dept)
        AuthorityAssignment.objects.filter(post=post).delete()
        AuthorityAssignment.objects.create(
            user=u, post=post, start_date=date(2020, 1, 1))
        sar = SAR.objects.create(cycle=self.cycle, employee=emp)
        inst = start_workflow(sar, u)
        task = inst.tasks.get()
        self.assertNotEqual(task.assignee, u)
        self.assertTrue(task.assignee.roles.filter(role="ADMIN").exists())  # parked on admin desk

    # --- fix 5: save_verified requires the pending desk task --------------

    def test_save_verified_rejected_without_desk_task(self):
        u1, u2 = _user("a@t.edu"), _user("x@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        _employee(u2, "T-X", self.dept, self.fac)
        sar = SAR.objects.create(
            cycle=self.cycle, employee=e1, status=SARStatus.LOCKED)
        # give u2 acted-on read access (previously allowed them to write!)
        inst = start_workflow(sar, u1)
        t = inst.tasks.get()
        t.assignee = u2
        t.status = TaskStatus.ACTED
        t.save()
        from apps.workflow.models import WorkflowAction
        WorkflowAction.objects.create(task=t, actor=u2, action="VERIFY")
        self._auth("x@t.edu")
        r = self.c.post(f"/api/v1/sar/sars/{sar.pk}/save_verified",
                        {"values": []}, format="json")
        self.assertEqual(r.status_code, 403)

    def test_save_verified_allowed_with_pending_task(self):
        u1 = _user("a@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(
            cycle=self.cycle, employee=e1, status=SARStatus.HOD_REVIEW)
        inst = start_workflow(sar, u1)   # task on self.hod's desk
        self.assertEqual(inst.tasks.get().assignee, self.hod)
        self._auth("hod@t.edu")
        r = self.c.post(f"/api/v1/sar/sars/{sar.pk}/save_verified",
                        {"values": []}, format="json")
        self.assertEqual(r.status_code, 200)

    # --- fix 6/7: evidence link + upload validation ------------------------

    def test_link_rejects_other_peoples_records(self):
        from apps.evidence.models import EvidenceFile
        from apps.forms.models import FormParameter
        u1, u2 = _user("a@t.edu"), _user("b@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        _employee(u2, "T-B", self.dept, self.fac)
        sar = SAR.objects.create(cycle=self.cycle, employee=e1)
        p = FormParameter.objects.filter(
            section__template=self.cycle.template).first()
        val = SARValue.objects.create(sar=sar, parameter=p)
        f = EvidenceFile.objects.create(owner=u2, original_name="x.pdf")
        self._auth("b@t.edu")
        r = self.c.post(f"/api/v1/evidence/files/{f.pk}/link",
                        {"model": "sar.SARValue", "object_id": str(val.pk)},
                        format="json")
        self.assertEqual(r.status_code, 403)

    def test_link_accepts_own_records(self):
        from apps.evidence.models import EvidenceFile
        from apps.forms.models import FormParameter
        u1 = _user("a@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(cycle=self.cycle, employee=e1)
        p = FormParameter.objects.filter(
            section__template=self.cycle.template).first()
        val = SARValue.objects.create(sar=sar, parameter=p)
        f = EvidenceFile.objects.create(owner=u1, original_name="x.pdf")
        self._auth("a@t.edu")
        r = self.c.post(f"/api/v1/evidence/files/{f.pk}/link",
                        {"model": "sar.SARValue", "object_id": str(val.pk)},
                        format="json")
        self.assertEqual(r.status_code, 200)

    def test_upload_rejects_disallowed_mime(self):
        _employee(_user("a@t.edu"), "T-A", self.dept, self.fac)
        self._auth("a@t.edu")
        blob = SimpleUploadedFile(
            "evil.exe", b"MZ...", content_type="application/x-msdownload")
        r = self.c.post("/api/v1/evidence/files/upload", {"file": blob})
        self.assertEqual(r.status_code, 400)
        self.assertIn("not allowed", r.data["detail"])

    def test_upload_accepts_pdf(self):
        _employee(_user("a@t.edu"), "T-A", self.dept, self.fac)
        self._auth("a@t.edu")
        blob = SimpleUploadedFile("ok.pdf", b"%PDF-1.4", content_type="application/pdf")
        r = self.c.post("/api/v1/evidence/files/upload", {"file": blob})
        self.assertEqual(r.status_code, 201)

    # --- fix 8: prefill preserves values only on genuinely manual parameters ---

    def test_prefill_preserves_manual_values(self):
        from apps.forms.models import FormParameter
        u1 = _user("a@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(cycle=self.cycle, employee=e1)
        p = FormParameter.objects.filter(
            section__template=self.cycle.template, data_source="ACTIVITY").first()
        self.assertIsNotNone(p)
        manual = SARValue.objects.create(
            sar=sar, parameter=p, number=99, source="MANUAL")
        other = FormParameter.objects.filter(
            section__template=self.cycle.template, data_source="ACTIVITY"
        ).exclude(pk=p.pk).first()

        class FakeRecord:
            pk = "fake-1"
            def __str__(self):
                return "fake record"

        orig = engine.resolve_activity
        engine.resolve_activity = (
            lambda emp, spec, year=None: [FakeRecord()])
        try:
            engine.prefill_sar(sar)
        finally:
            engine.resolve_activity = orig
        manual.refresh_from_db()
        self.assertEqual(manual.number, 1)             # invalid ACTIVITY manual claim replaced
        self.assertEqual(manual.source, "PREFILLED")
        if other:
            v = SARValue.objects.get(sar=sar, parameter=other)
            self.assertEqual(v.source, "PREFILLED")

    # --- fix 9: reopen decision jurisdiction ------------------------------

    def test_cross_faculty_dean_cannot_decide_reopen(self):
        from apps.sar.models import ReopenRequest
        u1, dean2 = _user("a@t.edu"), _user("d2@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        _employee(dean2, "T-D", self.dept2, self.fac2)
        UserRole.objects.create(user=dean2, role="DEAN")
        sar = SAR.objects.create(
            cycle=self.cycle, employee=e1, status=SARStatus.LOCKED)
        ReopenRequest.objects.create(sar=sar, requested_by=u1, reason="r")
        self._auth("d2@t.edu")
        r = self.c.post(f"/api/v1/sar/sars/{sar.pk}/decide_reopen",
                        {"approve": True}, format="json")
        self.assertEqual(r.status_code, 403)

    def test_same_faculty_dean_can_decide_reopen(self):
        from apps.sar.models import ReopenRequest
        u1, dean = _user("a@t.edu"), _user("d@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        _employee(dean, "T-D", self.dept, self.fac)
        UserRole.objects.create(user=dean, role="DEAN")
        sar = SAR.objects.create(
            cycle=self.cycle, employee=e1, status=SARStatus.LOCKED)
        ReopenRequest.objects.create(sar=sar, requested_by=u1, reason="r")
        self._auth("d@t.edu")
        r = self.c.post(f"/api/v1/sar/sars/{sar.pk}/decide_reopen",
                        {"approve": True}, format="json")
        self.assertEqual(r.status_code, 200)

    # --- external-link evidence -------------------------------------------

    def test_evidence_url_attach_and_serialized(self):
        from apps.forms.models import FormParameter
        u1 = _user("a@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(cycle=self.cycle, employee=e1)
        p = FormParameter.objects.filter(
            section__template=self.cycle.template).first()
        self._auth("a@t.edu")
        bad = self.c.post(f"/api/v1/sar/sars/{sar.pk}/evidence_url",
                          {"parameter": str(p.pk), "url": "javascript:x"},
                          format="json")
        self.assertEqual(bad.status_code, 400)          # http/https only
        ok = self.c.post(f"/api/v1/sar/sars/{sar.pk}/evidence_url",
                         {"parameter": str(p.pk),
                          "url": "https://doi.org/10.1/x"}, format="json")
        self.assertEqual(ok.status_code, 200)
        r = self.c.get(f"/api/v1/sar/sars/{sar.pk}/")
        ev = r.data["values"][0]["evidence"]
        self.assertEqual(ev[0]["url"], "https://doi.org/10.1/x")

    # --- fix 12: grievance dedupe ------------------------------------------

    def test_second_open_grievance_rejected(self):
        u1 = _user("a@t.edu")
        e1 = _employee(u1, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(
            cycle=self.cycle, employee=e1, status=SARStatus.LOCKED)
        self._auth("a@t.edu")
        r1 = self.c.post(f"/api/v1/sar/sars/{sar.pk}/grieve",
                         {"complaint": "first"}, format="json")
        r2 = self.c.post(f"/api/v1/sar/sars/{sar.pk}/grieve",
                         {"complaint": "second"}, format="json")
        self.assertEqual(r1.status_code, 200)
        self.assertEqual(r2.status_code, 400)

    # --- delegation loop guard --------------------------------------------

    def test_delegation_loop_keeps_original_assignee(self):
        a, b = _user("da@t.edu"), _user("db@t.edu")
        today = timezone.now().date()
        Delegation.objects.create(from_user=a, to_user=b, reason="x",
                                  from_date=today - timedelta(days=1),
                                  to_date=today + timedelta(days=5))
        Delegation.objects.create(from_user=b, to_user=a, reason="x",
                                  from_date=today - timedelta(days=1),
                                  to_date=today + timedelta(days=5))
        post = Post.objects.get(kind=PostKind.HOD, org_unit=self.dept)
        # remove the original holder so `a` is the only resolvable HoD
        AuthorityAssignment.objects.filter(user=self.hod, post=post).delete()
        AuthorityAssignment.objects.create(
            user=a, post=post, start_date=date(2020, 1, 1))
        u = _user("f@t.edu")
        emp = _employee(u, "T-A", self.dept, self.fac)
        sar = SAR.objects.create(cycle=self.cycle, employee=emp)
        inst = start_workflow(sar, u)
        task = inst.tasks.get()
        self.assertEqual(task.assignee, a)  # loop detected — stays put
