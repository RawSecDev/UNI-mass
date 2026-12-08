"""Workflow engine tests — routing, deadlines, delegation, escalation."""
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone

from django.core.management import call_command
from apps.accounts.models import UserRole
from apps.core.models import Tenant
from apps.forms.models import FormTemplate
from apps.org.models import (
    AuthorityAssignment, Campus, Delegation, Faculty, OrgUnit, Post, PostKind,
)
from apps.people.models import Employee
from apps.sar.models import CycleDeadline, EvaluationCycle, SAR
from apps.workflow.models import (
    AssigneeStrategy, RoutingRule, StageAction, TaskStatus, WorkflowDefinition,
    WorkflowStage,
)
from apps.workflow.services import act, escalate_overdue, start_workflow
from apps.notifications.models import Notification

User = get_user_model()


class FlowTest(TestCase):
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

        def u(email):
            return User.objects.create_user(email.split("@")[0], email, "x12345678")

        cls.hod = u("hod@t.edu")
        cls.hod_delegate = u("delegate@t.edu")
        cls.faculty = u("fac@t.edu")
        post = Post.objects.create(title="Chair", kind=PostKind.HOD, org_unit=cls.dept)
        AuthorityAssignment.objects.create(user=cls.hod, post=post, start_date=date(2020, 1, 1))

        wf = WorkflowDefinition.objects.create(name="SAR chain", doc_type="SAR", version=9)
        WorkflowStage.objects.create(
            definition=wf, key="hod_review", label="HoD verify", order=1,
            assignee_strategy=AssigneeStrategy.AUTHORITY_OF_ORG, post_kind=PostKind.HOD,
            allowed_actions=[StageAction.VERIFY, StageAction.RETURN],
            sla_days=5, status_hint="HOD_REVIEW")
        WorkflowStage.objects.create(
            definition=wf, key="final", label="Final", order=2, is_final=True,
            assignee_strategy=AssigneeStrategy.ROLE, role="VC",
            allowed_actions=[StageAction.APPROVE], status_hint="VC_REVIEW")
        RoutingRule.objects.create(doc_type="SAR", definition=wf, priority=1)
        cls.wf = wf

    def _emp_sar(self, profiled=True):
        emp_kwargs = dict(
            p_no=f"T-{Employee.objects.count():04d}", full_name="Test Faculty",
            designation="LECTURER", appointment_type="BPS_REGULAR",
            org_unit=self.dept, faculty=self.fac, official_email="f@t.edu",
            is_active=True,
        )
        if profiled:
            emp_kwargs.update(date_of_birth=date(1985, 1, 1), cnic="1",
                              cell="0300", bank_account="PK1")
        emp = Employee.objects.create(user=self.faculty, **emp_kwargs)
        if profiled:
            from apps.people.models import Experience, Qualification
            Qualification.objects.create(employee=emp, degree="PhD")
            Experience.objects.create(employee=emp, organization="U", post="L")
        return emp, SAR.objects.create(cycle=self.cycle, employee=emp)

    def test_submit_routes_to_dept_hod(self):
        _, sar = self._emp_sar()
        inst = start_workflow(sar, self.faculty)
        task = inst.tasks.get()
        self.assertEqual(task.assignee, self.hod)
        self.assertEqual(task.stage.key, "hod_review")

    def test_section_routes_to_parent_institute_director_when_section_post_vacant(self):
        director = User.objects.create_user("director", "director@t.edu", "x12345678")
        institute = OrgUnit.objects.create(
            name="Institute", code="INST", kind="INSTITUTE", faculty=self.fac)
        section = OrgUnit.objects.create(
            name="Section", code="SECT", kind="DEPARTMENT", faculty=self.fac, parent=institute)
        post = Post.objects.create(title="Director", kind=PostKind.HOD, org_unit=institute)
        AuthorityAssignment.objects.create(user=director, post=post, start_date=date(2020, 1, 1))
        emp_kwargs = dict(
            p_no="T-SECT-1", full_name="Section Faculty", designation="LECTURER",
            appointment_type="BPS_REGULAR", org_unit=section, faculty=self.fac,
            official_email="section@t.edu", is_active=True,
            date_of_birth=date(1985, 1, 1), cnic="1", cell="0300", bank_account="PK1")
        emp = Employee.objects.create(user=self.faculty, **emp_kwargs)
        from apps.people.models import Experience, Qualification
        Qualification.objects.create(employee=emp, degree="PhD")
        Experience.objects.create(employee=emp, organization="U", post="L")
        sar = SAR.objects.create(cycle=self.cycle, employee=emp)
        inst = start_workflow(sar, self.faculty)
        self.assertEqual(inst.tasks.get().assignee, director)

    def test_act_advances_and_completes(self):
        _, sar = self._emp_sar()
        inst = start_workflow(sar, self.faculty)
        act(inst.tasks.get(), self.hod, "VERIFY")
        self.assertEqual(inst.tasks.count(), 2)
        act(inst.tasks.filter(status=TaskStatus.PENDING).first(), self.hod, "APPROVE")
        inst.refresh_from_db()
        self.assertEqual(inst.status, "COMPLETED")

    def test_return_requires_comment(self):
        _, sar = self._emp_sar()
        inst = start_workflow(sar, self.faculty)
        with self.assertRaises(ValueError):
            act(inst.tasks.get(), self.hod, "RETURN")

    def test_deadline_blocks_action(self):
        _, sar = self._emp_sar()
        CycleDeadline.objects.create(
            cycle=self.cycle, stage_key="hod_review", label="HoD",
            due_date=timezone.now().date() - timedelta(days=1))
        inst = start_workflow(sar, self.faculty)
        with self.assertRaises(ValueError, msg="deadline"):
            act(inst.tasks.get(), self.hod, "VERIFY")

    def test_allow_late_deadline(self):
        _, sar = self._emp_sar()
        CycleDeadline.objects.create(
            cycle=self.cycle, stage_key="hod_review", label="HoD",
            due_date=timezone.now().date() - timedelta(days=1), allow_late=True)
        inst = start_workflow(sar, self.faculty)
        act(inst.tasks.get(), self.hod, "VERIFY")  # no raise

    def test_delegation_routes_task_to_delegate(self):
        Delegation.objects.create(
            from_user=self.hod, to_user=self.hod_delegate,
            reason="leave", from_date=timezone.now().date() - timedelta(days=1),
            to_date=timezone.now().date() + timedelta(days=5))
        _, sar = self._emp_sar()
        inst = start_workflow(sar, self.faculty)
        task = inst.tasks.get()
        self.assertEqual(task.assignee, self.hod_delegate)
        self.assertEqual(task.on_behalf_of, self.hod)

    def test_escalation_notifies_on_breach(self):
        _, sar = self._emp_sar()
        inst = start_workflow(sar, self.faculty)
        task = inst.tasks.get()
        task.due_at = timezone.now().date() - timedelta(days=2)
        task.save()
        n = escalate_overdue()
        self.assertEqual(n, 1)
        self.assertTrue(
            Notification.objects.filter(user=self.hod, kind="SLA_BREACH").exists())
        task.refresh_from_db()
        self.assertIsNotNone(task.escalated_at)
        # second sweep must not re-notify
        before = Notification.objects.count()
        escalate_overdue()
        self.assertEqual(Notification.objects.count(), before)

    def test_unknown_action_rejected(self):
        _, sar = self._emp_sar()
        inst = start_workflow(sar, self.faculty)
        with self.assertRaises(ValueError):
            act(inst.tasks.get(), self.hod, "EXPLODE")

    def test_reject_requires_reason(self):
        _, sar = self._emp_sar()
        inst = start_workflow(sar, self.faculty)
        task = inst.tasks.get()
        task.stage.allowed_actions = ["VERIFY", "REJECT"]
        task.stage.save(update_fields=["allowed_actions"])
        with self.assertRaises(ValueError):
            act(task, self.hod, "REJECT")  # no comment

    def test_parallel_stage_waits_for_all_assignees(self):
        # second holder of the same post kind in this dept
        other = User.objects.create_user("h2", "h2@t.edu", "x12345678")
        post = Post.objects.create(title="Chair2", kind=PostKind.HOD, org_unit=self.dept)
        AuthorityAssignment.objects.create(user=other, post=post, start_date=date(2020, 1, 1))
        stage = WorkflowStage.objects.get(definition=self.wf, key="hod_review")
        stage.is_parallel = True
        stage.save(update_fields=["is_parallel"])
        _, sar = self._emp_sar()
        inst = start_workflow(sar, self.faculty)
        tasks = list(inst.tasks.order_by("created_at"))
        self.assertEqual(len(tasks), 2)
        act(tasks[0], self.hod, "VERIFY")
        inst.refresh_from_db()
        self.assertEqual(inst.tasks.filter(status=TaskStatus.PENDING).count(), 1)
        act(inst.tasks.get(status=TaskStatus.PENDING), other, "VERIFY")
        self.assertEqual(inst.tasks.count(), 3)  # next stage opened after all acted


class TenantRoutingFallbackTest(TestCase):
    def test_routing_gap_does_not_cross_to_another_tenants_admin(self):
        own = Tenant.objects.create(name="Own University", code="own-uni")
        other = Tenant.objects.create(name="Other University", code="other-uni")
        foreign_admin = User.objects.create_user(
            "foreign.admin", "admin@other.test", "x12345678", tenant=other)
        own_admin = User.objects.create_user(
            "own.admin", "admin@own.test", "x12345678", tenant=own)
        UserRole.objects.create(user=foreign_admin, role="ADMIN", tenant=other)
        UserRole.objects.create(user=own_admin, role="ADMIN", tenant=own)
        faculty_user = User.objects.create_user(
            "own.faculty", "faculty@own.test", "x12345678", tenant=own)

        campus = Campus.objects.create(name="Own Campus", code="OWN", tenant=own)
        faculty = Faculty.objects.create(name="Own Faculty", code="OWN-F", campus=campus, tenant=own)
        dept = OrgUnit.objects.create(
            name="Own Department", code="OWN-D", kind="DEPARTMENT", faculty=faculty, tenant=own)
        template = FormTemplate.objects.create(
            doc_type="SAR", name="Tenant SAR", version=1, tenant=own)
        cycle = EvaluationCycle.objects.create(
            name="Own Cycle", template=template,
            period_from="2026-01-01", period_to="2026-12-31", tenant=own)
        employee = Employee.objects.create(
            user=faculty_user, p_no="OWN-0001", full_name="Own Faculty",
            designation="LECTURER", appointment_type="BPS_REGULAR",
            org_unit=dept, faculty=faculty, tenant=own)
        sar = SAR.objects.create(cycle=cycle, employee=employee, tenant=own)
        definition = WorkflowDefinition.objects.create(
            name="Own workflow", doc_type="SAR", version=1, tenant=own)
        WorkflowStage.objects.create(
            definition=definition, key="missing_role", label="Missing role", order=1,
            assignee_strategy=AssigneeStrategy.ROLE, role="NO_SUCH_ROLE",
            allowed_actions=[StageAction.VERIFY], tenant=own)

        instance = start_workflow(sar, faculty_user)

        self.assertEqual(instance.tasks.get().assignee, own_admin)
