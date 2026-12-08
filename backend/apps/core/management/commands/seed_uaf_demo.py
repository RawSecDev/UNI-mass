"""Fabricated UAF tenant and complete university demo user set.

All people are synthetic and use the reserved `.test` domain. This seed is for
local acceptance/demo data only — never real university personal data.
"""
from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import Role, Scope, UserRole
from apps.core.models import Tenant
from apps.core.tenancy import tenant_context
from apps.forms.models import FormTemplate
from apps.org.models import AuthorityAssignment, OrgUnit, Post, PostKind
from apps.org.uaf_hierarchy import seed_uaf_hierarchy
from apps.people.models import AppointmentType, Designation, Employee
from apps.sar.models import CycleDeadline, EvaluationCycle
from apps.workflow.models import (
    AssigneeStrategy, RoutingRule, StageAction, WorkflowDefinition, WorkflowStage,
)

User = get_user_model()
PASSWORD = "Test@12345"


class Command(BaseCommand):
    help = "Seed the University of Agriculture Faisalabad demo tenant, hierarchy, workflow and users."

    def handle(self, *args, **opts):
        tenant, _ = Tenant.objects.update_or_create(
            code="uaf",
            defaults={
                "name": "University of Agriculture, Faisalabad",
                "status": "ACTIVE",
                "plan": "enterprise",
                "contact_email": "admin@uaf.test",
                "is_active": True,
            },
        )
        call_command("seed_canonical_datapool")
        with tenant_context(tenant):
            seed_uaf_hierarchy()
            call_command("seed_sar2026")
            self._workflow()
            self._users(tenant)
        self.stdout.write(self.style.SUCCESS(
            f"uaf: demo university ready — {User.objects.filter(tenant=tenant).count()} tenant users; password for all UAF test users: {PASSWORD}"
        ))

    def _workflow(self):
        tpl = FormTemplate.objects.get(doc_type="SAR", version=1)
        wf, _ = WorkflowDefinition.objects.update_or_create(
            name="UAF SAR chain", doc_type="SAR", version=1,
        )
        WorkflowStage.objects.update_or_create(
            definition=wf, key="hod_review",
            defaults={
                "label": "HoD verification & G1", "order": 1,
                "assignee_strategy": AssigneeStrategy.AUTHORITY_OF_ORG, "post_kind": PostKind.HOD,
                "allowed_actions": [StageAction.VERIFY, StageAction.SCORE, StageAction.RETURN, StageAction.FORWARD],
                "sla_days": 7, "status_hint": "HOD_REVIEW",
            },
        )
        WorkflowStage.objects.update_or_create(
            definition=wf, key="dean_review",
            defaults={
                "label": "Dean verification & G2", "order": 2,
                "assignee_strategy": AssigneeStrategy.AUTHORITY_OF_FACULTY, "post_kind": PostKind.DEAN,
                "allowed_actions": [StageAction.VERIFY, StageAction.SCORE, StageAction.RETURN, StageAction.FORWARD],
                "sla_days": 7, "status_hint": "DEAN_REVIEW",
            },
        )
        WorkflowStage.objects.update_or_create(
            definition=wf, key="vc_review",
            defaults={
                "label": "VC approval & lock", "order": 3,
                "assignee_strategy": AssigneeStrategy.ROLE, "role": Role.VC,
                "is_final": True,
                "allowed_actions": [StageAction.APPROVE, StageAction.SCORE, StageAction.RETURN],
                "status_hint": "VC_REVIEW",
            },
        )
        RoutingRule.objects.update_or_create(doc_type="SAR", priority=100, defaults={"definition": wf})
        cycle, _ = EvaluationCycle.objects.update_or_create(
            name="UAF SAR 2026",
            defaults={
                "template": tpl,
                "period_from": date(2026, 1, 1), "period_to": date(2026, 12, 31),
                "status": "OPEN",
            },
        )
        today = timezone.now().date()
        for key, label, days in [
            ("faculty", "Faculty submission", 20),
            ("hod_review", "HoD verification", 30),
            ("dean_review", "Dean verification", 40),
            ("vc_review", "VC approval", 50),
        ]:
            CycleDeadline.objects.update_or_create(
                cycle=cycle, stage_key=key,
                defaults={"label": label, "due_date": today + timedelta(days=days), "allow_late": True},
            )

    def _user(self, tenant, username, email, name, staff=False):
        user = User.objects.filter(email=email).first()
        if user and user.tenant_id not in (None, tenant.id):
            raise RuntimeError(f"{email} already belongs to another tenant")
        if user is None:
            user = User.objects.create_user(username, email, PASSWORD, tenant=tenant, first_name=name, is_staff=staff)
        user.username = username
        user.first_name = name
        user.tenant = tenant
        user.is_staff = staff
        user.is_active = True
        user.set_password(PASSWORD)
        user.save()
        return user

    def _role(self, user, role, scope, org_unit=None):
        row = UserRole.objects.filter(user=user, role=role).first()
        if row is None:
            return UserRole.objects.create(user=user, role=role, scope=scope, org_unit=org_unit)
        changed = []
        if row.scope != scope:
            row.scope = scope
            changed.append("scope")
        if row.org_unit_id != (org_unit.id if org_unit else None):
            row.org_unit = org_unit
            changed.append("org_unit")
        if changed:
            row.save(update_fields=changed)
        return row

    def _employee(self, user, p_no, name, designation, org_code, bps=None):
        org_unit = OrgUnit.objects.get(code=org_code) if org_code else None
        emp, _ = Employee.objects.update_or_create(
            p_no=p_no,
            defaults={
                "user": user,
                "full_name": name,
                "designation": designation,
                "appointment_type": AppointmentType.BPS_REGULAR,
                "bps_grade": bps,
                "org_unit": org_unit,
                "faculty": org_unit.faculty if org_unit else None,
                "official_email": user.email,
                "is_active": True,
            },
        )
        if user.p_no != p_no:
            user.p_no = p_no
            user.save(update_fields=["p_no"])
        return emp

    def _authority(self, user, kind, org_code=None, null_unit=False):
        org_unit = None if null_unit else OrgUnit.objects.get(code=org_code)
        post = Post.objects.get(kind=kind, org_unit=org_unit)
        active = AuthorityAssignment.objects.filter(post=post, end_date__isnull=True).first()
        today = timezone.now().date()
        if active and active.user_id != user.id:
            active.end_date = today
            active.save(update_fields=["end_date"])
            active = None
        if active is None:
            AuthorityAssignment.objects.create(user=user, post=post, start_date=today)

    def _users(self, tenant):
        def unit(code):
            return OrgUnit.objects.get(code=code) if code else None

        specs = [
            # username, email, name, role, scope, designation, org unit, BPS, staff, authority
            ("uaf.admin", "admin@uaf.test", "UAF System Administrator", Role.ADMIN, Scope.UNIVERSITY, Designation.ADMIN_OFFICER, "ITRCDB", 17, True, None),
            ("uaf.registrar", "registrar@uaf.test", "UAF Registrar", Role.REGISTRAR, Scope.UNIVERSITY, Designation.REGISTRAR, "REGISTRAR-OFFICE", 20, False, None),
            ("uaf.hr", "hr.director@uaf.test", "UAF Director Human Resource", Role.REGISTRAR, Scope.UNIVERSITY, Designation.DIRECTOR, "HR-DIR", 20, False, None),
            ("uaf.treasurer", "treasurer@uaf.test", "UAF Treasurer", Role.FACULTY, Scope.SELF, Designation.TREASURER, "TREASURER-OFFICE", 20, False, None),
            ("uaf.controller", "controller@uaf.test", "UAF Controller of Examinations", Role.FACULTY, Scope.SELF, Designation.CONTROLLER_EXAM, "CONTROLLER-EXAM", 20, False, None),
            ("uaf.qec", "qec.director@uaf.test", "UAF Director QEC", Role.FACULTY, Scope.SELF, Designation.DIRECTOR, "QEC", 20, False, None),
            ("uaf.oric.director", "oric.director@uaf.test", "Professor UAF ORIC Director", Role.ORIC, Scope.UNIVERSITY, Designation.PROFESSOR, "CS", 21, False, (PostKind.ORIC_HEAD, "ORIC")),
            ("uaf.oric.rdo", "oric.rdo@uaf.test", "UAF ORIC Research Operations Manager", Role.ORIC, Scope.UNIVERSITY, Designation.MANAGER, "ORIC-RDO", 18, False, None),
            ("uaf.oric.innovation", "oric.innovation@uaf.test", "UAF ORIC Innovation Officer", Role.ORIC, Scope.UNIVERSITY, Designation.RESEARCH_OFFICER, "ORIC-INNOVATION", 17, False, None),
            ("uaf.oric.commercial", "oric.commercial@uaf.test", "UAF ORIC Commercialization Manager", Role.ORIC, Scope.UNIVERSITY, Designation.MANAGER, "ORIC-COMMERCIALIZATION", 18, False, None),
            ("uaf.dean.sci", "dean.sci@uaf.test", "UAF Dean Faculty of Sciences", Role.DEAN, Scope.FACULTY, Designation.PROFESSOR, "CS", 21, False, (PostKind.DEAN, "DEAN-SCI")),
            ("uaf.hod.cs", "hod.cs@uaf.test", "UAF Chairman Computer Science", Role.HOD, Scope.DEPARTMENT, Designation.ASSOC_PROF, "CS", 20, False, (PostKind.HOD, "CS")),
            ("uaf.principal.tts", "principal.tts@uaf.test", "UAF Principal TTS College", Role.PRINCIPAL, Scope.CAMPUS, Designation.PROFESSOR, "TTS-COLLEGE", 21, False, (PostKind.PRINCIPAL, "TTS-COLLEGE")),
            ("uaf.vc", "vc@uaf.test", "UAF Vice Chancellor", Role.VC, Scope.UNIVERSITY, Designation.PROFESSOR, "CS", 22, False, (PostKind.VC, None)),
            ("uaf.faculty1", "faculty1@uaf.test", "UAF Faculty One", Role.FACULTY, Scope.SELF, Designation.ASST_PROF, "CS", 19, False, None),
            ("uaf.faculty2", "faculty2@uaf.test", "UAF Faculty Two", Role.FACULTY, Scope.SELF, Designation.LECTURER, "CS", 18, False, None),
            ("uaf.faculty3", "faculty3@uaf.test", "UAF Faculty Three", Role.FACULTY, Scope.SELF, Designation.ASSOC_PROF, "BOTANY", 20, False, None),
            ("uaf.auditor", "auditor@uaf.test", "UAF Auditor", Role.AUDITOR, Scope.UNIVERSITY, Designation.ADMIN_OFFICER, "MONITORING-EVAL", 18, False, None),
            ("uaf.grievance", "grievance@uaf.test", "UAF Grievance Committee Member", Role.GRIEVANCE, Scope.UNIVERSITY, Designation.PROFESSOR, "CS", 21, False, None),
        ]

        Post.objects.get_or_create(
            kind=PostKind.VC, org_unit=None,
            defaults={"title": "Vice Chancellor"},
        )
        for index, (username, email, name, role, scope, designation, org_code, bps, staff, authority) in enumerate(specs, 1):
            user = self._user(tenant, username, email, name, staff)
            org = unit(org_code)
            role_jurisdiction = org
            if authority:
                _, authority_org = authority
                role_jurisdiction = unit(authority_org) if authority_org else None
            self._role(user, role, scope, role_jurisdiction)
            self._employee(user, f"UAF-{index:04d}", name, designation, org_code, bps)
            if authority:
                kind, authority_org = authority
                self._authority(user, kind, authority_org, null_unit=authority_org is None)
