"""Fabricated demo data — NO real personal data (per plan §15)."""
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand

from apps.accounts.models import Role, Scope, UserRole
from apps.forms.models import FormTemplate
from apps.org.models import (
    AuthorityAssignment, Campus, Faculty, OrgUnit, OrgUnitKind, Post, PostKind,
)
from apps.people.models import AppointmentType, Designation, Employee
from apps.sar.models import EvaluationCycle, SAR, SARStatus
from apps.workflow.models import (
    AssigneeStrategy, RoutingRule, StageAction, WorkflowDefinition, WorkflowStage,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Seed demo org, users, SAR workflow + cycle (all fabricated)."

    def handle(self, *args, **opts):
        if User.objects.filter(username="admin").exists():
            self.stdout.write("Demo already seeded.")
            return

        admin = User.objects.create_superuser("admin", "admin@demo.edu", "admin123")
        campus = Campus.objects.create(name="Main Campus", code="MAIN", is_main=True)
        fac = Faculty.objects.create(name="Faculty of Sciences", code="SCI", campus=campus)
        dept = OrgUnit.objects.create(
            name="Dept. of Demo Sciences", code="DS", kind=OrgUnitKind.DEPARTMENT, faculty=fac
        )
        oric = OrgUnit.objects.create(
            name="ORIC", code="ORIC", kind=OrgUnitKind.OFFICE, faculty=None
        )

        def mkuser(un, email, name, pw="demo1234"):
            u = User.objects.create_user(un, email, pw)
            u.first_name = name
            u.save()
            return u

        hod = mkuser("hod", "hod@demo.edu", "Demo HoD")
        dean = mkuser("dean", "dean@demo.edu", "Demo Dean")
        vc = mkuser("vc", "vc@demo.edu", "Demo VC")
        oric_user = mkuser("oric", "oric@demo.edu", "Demo ORIC Officer")
        faculty_user = mkuser("faculty1", "fac1@demo.edu", "Dr. Demo Faculty")

        UserRole.objects.create(user=hod, role=Role.HOD, scope=Scope.DEPARTMENT, org_unit=dept)
        UserRole.objects.create(user=dean, role=Role.DEAN, scope=Scope.FACULTY)
        UserRole.objects.create(user=vc, role=Role.VC, scope=Scope.UNIVERSITY)
        UserRole.objects.create(user=oric_user, role=Role.ORIC, scope=Scope.UNIVERSITY)
        UserRole.objects.create(user=faculty_user, role=Role.FACULTY, scope=Scope.SELF)
        UserRole.objects.create(user=admin, role=Role.ADMIN, scope=Scope.UNIVERSITY)

        p_hod = Post.objects.create(title="Chairperson", kind=PostKind.HOD, org_unit=dept)
        p_dean = Post.objects.create(title="Dean", kind=PostKind.DEAN)
        p_vc = Post.objects.create(title="Vice Chancellor", kind=PostKind.VC)
        AuthorityAssignment.objects.create(user=hod, post=p_hod, start_date=date(2020, 1, 1))
        AuthorityAssignment.objects.create(user=dean, post=p_dean, start_date=date(2020, 1, 1))
        AuthorityAssignment.objects.create(user=vc, post=p_vc, start_date=date(2020, 1, 1))

        emp = Employee.objects.create(
            user=faculty_user, p_no="D-0001", full_name="Dr. Demo Faculty",
            designation=Designation.ASST_PROF, appointment_type=AppointmentType.BPS_REGULAR,
            bps_grade=19, org_unit=dept, faculty=fac,
            date_of_birth=date(1985, 3, 1), date_of_joining=date(2015, 6, 1),
            cnic="00000-0000000-0", official_email="fac1@demo.edu",
            cell="03000000000",
        )
        faculty_user.p_no = emp.p_no
        faculty_user.save(update_fields=["p_no"])

        # SAR 2026 workflow: Faculty submit → HoD → Dean → VC (lock)
        wf = WorkflowDefinition.objects.create(
            name="SAR chain (Faculty → HoD → Dean → VC)", doc_type="SAR", version=1
        )
        WorkflowStage.objects.create(
            definition=wf, key="hod_review", label="HoD verification & G1", order=1,
            assignee_strategy=AssigneeStrategy.AUTHORITY_OF_ORG, post_kind=PostKind.HOD,
            allowed_actions=[StageAction.VERIFY, StageAction.SCORE, StageAction.RETURN, StageAction.FORWARD],
            sla_days=10,
        )
        WorkflowStage.objects.create(
            definition=wf, key="dean_review", label="Dean verification & G2", order=2,
            assignee_strategy=AssigneeStrategy.AUTHORITY_OF_FACULTY, post_kind=PostKind.DEAN,
            allowed_actions=[StageAction.VERIFY, StageAction.SCORE, StageAction.RETURN, StageAction.FORWARD],
            sla_days=11,
        )
        WorkflowStage.objects.create(
            definition=wf, key="vc_review", label="VC review, G3 & lock", order=3,
            assignee_strategy=AssigneeStrategy.AUTHORITY_OF_FACULTY, post_kind=PostKind.VC,
            allowed_actions=[StageAction.APPROVE, StageAction.SCORE, StageAction.RETURN, StageAction.REJECT],
            is_final=True,
        )
        RoutingRule.objects.create(doc_type="SAR", definition=wf, priority=100)

        tpl = FormTemplate.objects.create(
            doc_type="SAR", name="SAR-2026 (Science Faculties)", version=1,
        )
        call_command("seed_sar2026")
        tpl = FormTemplate.objects.get(doc_type="SAR", version=1)
        cycle = EvaluationCycle.objects.create(
            name="SAR 2026", template=tpl,
            period_from=date(2026, 1, 1), period_to=date(2026, 12, 31),
            status="OPEN",
        )
        SAR.objects.create(cycle=cycle, employee=emp, status=SARStatus.DRAFT)

        self.stdout.write(self.style.SUCCESS(
            "Seeded. Users: admin/admin123 · faculty1·hod·dean·vc·oric (demo1234)"
        ))
