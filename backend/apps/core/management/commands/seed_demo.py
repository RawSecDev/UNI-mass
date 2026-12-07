"""Fabricated demo data — NO real personal data (per plan §15)."""
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand

from apps.accounts.models import Role, Scope, UserRole
from apps.core.models import Tenant
from apps.core.tenancy import tenant_context
from apps.org.uaf_hierarchy import seed_uaf_hierarchy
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
        tenant, _ = Tenant.objects.get_or_create(
            code="demo-uni",
            defaults={"name": "Demo University", "status": "ACTIVE", "plan": "enterprise",
                      "contact_email": "admin@demo.edu"},
        )
        with tenant_context(tenant):
            self._seed(tenant)
            seed_uaf_hierarchy()

    def _seed(self, tenant):
        if not User.objects.filter(username="admin").exists():
            self._seed_base()
        # users don't inherit TenantModel — assign explicitly
        User.objects.filter(tenant__isnull=True).exclude(is_superuser=True).update(tenant=tenant)
        self._repair()
        self._seed_extra()
        self.stdout.write(self.style.SUCCESS(
            "Seeded. Users: admin/admin123 · fac1-4·hod·hod2·dean·vc·oric (demo1234)"
        ))

    def _seed_base(self):
        admin = User.objects.create_superuser("admin", "admin@demo.edu", "admin123")
        campus = Campus.objects.create(name="Main Campus", code="MAIN", is_main=True)
        fac = Faculty.objects.create(name="Faculty of Sciences", code="SCI", campus=campus)
        dept = OrgUnit.objects.create(
            name="Dept. of Demo Sciences", code="DS", kind=OrgUnitKind.DEPARTMENT, faculty=fac
        )
        OrgUnit.objects.create(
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

        dean_office = OrgUnit.objects.create(
            name="Dean's Office (Sciences)", code="DEAN-SCI", kind=OrgUnitKind.OFFICE, faculty=fac
        )
        p_hod = Post.objects.create(title="Chairperson", kind=PostKind.HOD, org_unit=dept)
        p_dean = Post.objects.create(title="Dean", kind=PostKind.DEAN, org_unit=dean_office)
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
            sla_days=10, status_hint="HOD_REVIEW",
        )
        WorkflowStage.objects.create(
            definition=wf, key="dean_review", label="Dean verification & G2", order=2,
            assignee_strategy=AssigneeStrategy.AUTHORITY_OF_FACULTY, post_kind=PostKind.DEAN,
            allowed_actions=[StageAction.VERIFY, StageAction.SCORE, StageAction.RETURN, StageAction.FORWARD],
            sla_days=11, status_hint="DEAN_REVIEW",
        )
        WorkflowStage.objects.create(
            definition=wf, key="vc_review", label="VC review, G3 & lock", order=3,
            assignee_strategy=AssigneeStrategy.ROLE, role=Role.VC,
            allowed_actions=[StageAction.APPROVE, StageAction.SCORE, StageAction.RETURN, StageAction.REJECT],
            is_final=True, status_hint="VC_REVIEW",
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

    def _repair(self):
        """Idempotent fixes for DBs seeded before routing/status-hint fixes."""
        from apps.workflow.models import TaskStatus, WorkflowStage, WorkflowTask
        from apps.workflow.services import resolve_assignee
        from django.utils import timezone

        fac = Faculty.objects.filter(code="SCI").first()
        # dean post must sit under the faculty (AUTHORITY_OF_FACULTY resolution)
        dean_post = Post.objects.filter(kind=PostKind.DEAN).first()
        if fac and (dean_post and not dean_post.org_unit_id):
            office, _ = OrgUnit.objects.get_or_create(
                code="DEAN-SCI",
                defaults={"name": "Dean's Office (Sciences)", "kind": OrgUnitKind.OFFICE, "faculty": fac},
            )
            dean_post.org_unit = office
            dean_post.save(update_fields=["org_unit"])
        # status hints + VC role strategy on the SAR chain
        hints = {"hod_review": "HOD_REVIEW", "dean_review": "DEAN_REVIEW", "vc_review": "VC_REVIEW"}
        for key, hint in hints.items():
            WorkflowStage.objects.filter(key=key).update(status_hint=hint)
        WorkflowStage.objects.filter(key="vc_review").update(
            assignee_strategy=AssigneeStrategy.ROLE, role=Role.VC
        )
        # re-assign orphan pending tasks (assignee=NULL from unresolved posts)
        for t in WorkflowTask.objects.filter(status=TaskStatus.PENDING, assignee__isnull=True):
            t.assignee = resolve_assignee(t.stage, t.instance)
            t.save(update_fields=["assignee"])
        # resync SAR statuses that drifted from their open task's stage
        for t in WorkflowTask.objects.filter(
            status=TaskStatus.PENDING, instance__subject_type__model="sar"
        ).select_related("instance", "stage"):
            sar = t.instance.subject
            hint = t.stage.status_hint
            if sar and hint and sar.status != hint:
                sar.status = hint
                sar.save(update_fields=["status"])
        # cycle deadlines (relative to today so the demo never expires)
        from apps.sar.models import CycleDeadline, EvaluationCycle
        cyc = EvaluationCycle.objects.filter(name="SAR 2026").first()
        if cyc and not cyc.deadlines.exists():
            today = timezone.now().date()
            for key, label, days in [
                ("faculty", "Faculty submission", 20),
                ("hod_review", "HoD verification", 30),
                ("dean_review", "Dean verification", 40),
                ("vc_review", "VC approval & lock", 50),
            ]:
                CycleDeadline.objects.create(
                    cycle=cyc, stage_key=key, label=label,
                    due_date=today + timedelta(days=days),
                )
        self._complete_profiles()

    def _complete_profiles(self):
        """Fill demo profiles to 100% so the SAR-submit completeness gate passes."""
        from apps.people.models import Experience, Qualification
        for i, emp in enumerate(Employee.objects.filter(p_no__startswith="D-"), start=1):
            changed = []
            for field, val in {
                "date_of_birth": date(1980 + i, 3, 1),
                "cell": f"0300000000{i}",
                "bank_name": "Demo Bank",
                "bank_branch": "University Branch",
                "bank_account": f"PK00DEMO000000000000{i:02d}",
            }.items():
                if not getattr(emp, field):
                    setattr(emp, field, val)
                    changed.append(field)
            if changed:
                emp.save(update_fields=changed)
            if not emp.qualifications.exists():
                Qualification.objects.create(
                    employee=emp, degree="PhD (relevant field)",
                    institute="Demo University", year=2014 + i, grade="—")
            if not emp.experiences.exists():
                Experience.objects.create(
                    employee=emp, organization="Demo University",
                    post=emp.get_designation_display(),
                    from_date=emp.date_of_joining or date(2015, 1, 1))
            if not emp.designation_history.exists():
                from apps.people.models import DesignationHistory
                # staggered start dates so TTS year-1/2/3+ rules all get exercised
                DesignationHistory.objects.create(
                    employee=emp, designation=emp.designation,
                    appointment_type=emp.appointment_type,
                    from_date=date(2026 - i, 7, 1))
        self._seed_track()
        self._seed_office_map()

    def _seed_office_map(self):
        """Register → verifying office routing table (config, not code)."""
        from apps.oric.models import (
            Award, ConsultancyAgreement, IndustryLinkage, InventionDisclosure,
            OutreachActivity, Patent, Project, Publication, ResearchGrant,
            Startup, Supervision, Technology, VerificationOfficeMap,
        )
        for model in (Publication, ResearchGrant, Project, Patent, Startup,
                      Award, Supervision, OutreachActivity, ConsultancyAgreement,
                      Technology, IndustryLinkage, InventionDisclosure):
            VerificationOfficeMap.objects.get_or_create(
                category=model._meta.model_name, defaults={"office": "ORIC"})

    def _seed_track(self):
        """Legacy 5-year performance rows so SAR pages show the trend."""
        from apps.sar.models import SARPerformanceYear
        import random
        rng = random.Random(42)  # stable demo values
        for emp in Employee.objects.filter(p_no__startswith="D-"):
            for year in range(2021, 2026):
                SARPerformanceYear.objects.get_or_create(
                    employee=emp, year=year,
                    defaults={"total_marks": rng.randint(55, 92), "source": "LEGACY"},
                )

    def _seed_extra(self):
        """More faculty + ORIC records in every status — additive, idempotent."""
        from apps.oric.models import Award, IndustryLinkage, Publication, ResearchGrant, Supervision
        from apps.workflow.services import start_workflow

        if Employee.objects.filter(p_no="D-0002").exists():
            return
        dept = OrgUnit.objects.get(code="DS")
        fac = dept.faculty
        cycle = EvaluationCycle.objects.get(name="SAR 2026")
        dept2 = OrgUnit.objects.create(
            name="Dept. of Applied Math", code="MATH", kind=OrgUnitKind.DEPARTMENT, faculty=fac
        )
        hod2 = User.objects.create_user("hod2", "hod2@demo.edu", "demo1234")
        hod2.first_name = "Demo HoD Math"; hod2.save()
        UserRole.objects.create(user=hod2, role=Role.HOD, scope=Scope.DEPARTMENT, org_unit=dept2)
        p_hod2 = Post.objects.create(title="Chairperson", kind=PostKind.HOD, org_unit=dept2)
        AuthorityAssignment.objects.create(user=hod2, post=p_hod2, start_date=date(2021, 1, 1))

        def mkfac(un, email, name, p_no, desig, unit):
            u = User.objects.create_user(un, email, "demo1234")
            u.first_name = name; u.p_no = p_no; u.save()
            UserRole.objects.create(user=u, role=Role.FACULTY, scope=Scope.SELF)
            return Employee.objects.create(
                user=u, p_no=p_no, full_name=name, designation=desig,
                appointment_type=AppointmentType.BPS_REGULAR, bps_grade=18,
                org_unit=unit, faculty=fac, date_of_joining=date(2018, 1, 1),
                cnic="00000-0000000-0", official_email=email,
            )

        fac2 = mkfac("fac2", "fac2@demo.edu", "Dr. Amina Raza", "D-0002", Designation.LECTURER, dept)
        fac3 = mkfac("fac3", "fac3@demo.edu", "Dr. Bilal Khan", "D-0003", Designation.ASSOC_PROF, dept)
        fac4 = mkfac("fac4", "fac4@demo.edu", "Dr. Sara Ahmed", "D-0004", Designation.ASST_PROF, dept2)

        fac1 = Employee.objects.get(p_no="D-0001")
        # fac2 submits through the real engine — lands on the dept HoD desk
        sar2 = SAR.objects.create(cycle=cycle, employee=fac2, status=SARStatus.DRAFT)
        sar2.workflow_instance = start_workflow(sar2, submitted_by=fac2.user, doc_type="SAR")
        sar2.status = SARStatus.SUBMITTED
        sar2.save(update_fields=["workflow_instance", "status"])
        SAR.objects.create(cycle=cycle, employee=fac3, status=SARStatus.DRAFT)
        SAR.objects.create(cycle=cycle, employee=fac4, status=SARStatus.DRAFT)

        # ORIC records across every status for fac1 + some for others
        Publication.objects.create(
            employee=fac1, title="Claimed paper — pending ORIC", journal="J Demo",
            year=2026, impact_factor=3.2, status="CLAIMED",
        )
        Publication.objects.create(
            employee=fac2, title="Fac2 paper", journal="J Two", year=2026,
            impact_factor=4.0, status="CLAIMED",
        )
        ResearchGrant.objects.create(
            employee=fac1, title="HEC NRPU demo grant", funding_agency="HEC",
            amount_million=2.5, role="PI", year=2026, status="CLAIMED",
        )
        ResearchGrant.objects.create(
            employee=fac1, title="Industry pilot grant", funding_agency="Nestlé",
            amount_million=0.8, role="CO_PI", year=2025, status="DRAFT",
        )
        Supervision.objects.create(
            employee=fac1, student_name="M. Akram", level="MS", role="SUPERVISOR",
            produced=True, year=2026, status="VERIFIED",
        )
        Award.objects.create(
            employee=fac1, title="Best Teacher 2025", level="NATIONAL",
            body="University body", year=2025, status="REJECTED",
            rejection_reason="Certificate copy not attached — re-upload.",
        )
        IndustryLinkage.objects.create(
            employee=fac1, party="AgriTech Pvt Ltd", kind="MOU",
            international=False, year=2026, status="CLAIMED",
        )
