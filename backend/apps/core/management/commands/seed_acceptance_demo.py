"""Realistic fabricated multi-tenant acceptance data.

These are synthetic people at `.test` domains — never real personal data. The
purpose is end-to-end UI/API/workflow verification with multiple universities,
roles, verified/unverified datapool rows, QEC data and SAR cycles.
"""
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import Role, Scope, UserRole
from apps.core.models import Tenant
from apps.core.tenancy import tenant_context
from apps.forms.models import FormTemplate
from apps.org.models import (
    AcademicProgram, AssessmentCriterionResult, AuthorityAssignment,
    CorrectiveAction, Course, Faculty, OrgUnit, Post, PostKind,
    ProgramEnrollment, ProgramLearningOutcome, ProgramSelfAssessment,
    TtsEligibilityRule,
)
from apps.org.uaf_hierarchy import seed_uaf_hierarchy
from apps.oric.models import (
    Award, ConsultancyAgreement, CourseCLO, CourseFile, FacultyDevelopment,
    IndustryLinkage, InventionDisclosure, OutreachActivity, Patent,
    ProfessionalService, Project,
    Publication, ResearchGrant, Startup, Supervision, TeachingAssignment,
    Technology, VerificationOfficeMap,
)
from apps.people.models import AppointmentType, Designation, DesignationHistory, Employee, Experience, Qualification
from apps.sar.models import CycleDeadline, EvaluationCycle, SAR, SARStatus
from apps.workflow.models import (
    AssigneeStrategy, RoutingRule, StageAction, WorkflowDefinition, WorkflowStage,
)

User = get_user_model()
PASSWORD = "Test@12345"


class Command(BaseCommand):
    help = "Seed realistic fabricated multi-university acceptance-test data."

    def add_arguments(self, parser):
        parser.add_argument("--single", choices=["north", "south"], help="Seed only one tenant.")

    def handle(self, *args, **opts):
        all_specs = [
            ("north-test", "North Test University", "north.test"),
            ("south-test", "South Test University", "south.test"),
        ]
        if opts.get("single"):
            all_specs = [x for x in all_specs if x[0].startswith(opts["single"])]
        for spec in all_specs:
            tenant, _ = Tenant.objects.get_or_create(
                code=spec[0],
                defaults={"name": spec[1], "status": "ACTIVE", "plan": "enterprise", "contact_email": f"admin@{spec[2]}"},
            )
            with tenant_context(tenant):
                self._seed_tenant(tenant, spec[2])
        self.stdout.write(self.style.SUCCESS(
            f"Acceptance tenants seeded. Password for all test users: {PASSWORD}"
        ))

    def user(self, username, email, tenant, first_name=""):
        u, created = User.objects.get_or_create(
            username=username,
            defaults={"email": email, "tenant": tenant, "first_name": first_name},
        )
        if created:
            u.set_password(PASSWORD)
            u.save()
        changed = []
        if u.tenant_id != tenant.id:
            u.tenant = tenant; changed.append("tenant")
        if u.is_staff:
            u.is_staff = False; changed.append("is_staff")
        if u.is_superuser:
            u.is_superuser = False; changed.append("is_superuser")
        if changed:
            u.save(update_fields=changed)
        return u

    def role(self, user, role, scope, org_unit=None):
        UserRole.objects.get_or_create(user=user, role=role, scope=scope, org_unit=org_unit)

    def _seed_tenant(self, tenant, domain):
        prefix = tenant.code.split("-")[0]
        seed_uaf_hierarchy()
        User.objects.filter(tenant=tenant).update(is_staff=False, is_superuser=False)
        if Employee.objects.filter(p_no=f"{prefix.upper()}-0001").exists():
            # Idempotent repair pass: earlier seeds did not populate row-level
            # evidence URLs, which are required for end-to-end SAR submission.
            models = (Publication, ResearchGrant, Project, Patent, Startup, Award, Supervision,
                      OutreachActivity, ConsultancyAgreement, Technology, IndustryLinkage,
                      InventionDisclosure, TeachingAssignment, CourseFile, CourseCLO,
                      ProfessionalService, FacultyDevelopment)
            repaired = 0
            for model in models:
                repaired += model.objects.filter(status="VERIFIED", evidence_url="").update(
                    evidence_url=f"https://evidence.example.test/{tenant.code}/{model._meta.model_name}")
            for emp in Employee.objects.select_related("user").all():
                label = "Assistant Professor" if emp.designation == Designation.ASST_PROF else "Lecturer"
                emp.experiences.filter(post__in=("Dr", "Dr Ayesha", "Dr Hamza")).update(post=label)
            self.stdout.write(f"{tenant.code}: already seeded ({repaired} evidence refs repaired)")
            return

        fac = Faculty.objects.get(code="SCI")
        dept = OrgUnit.objects.get(code="CS")
        dean_office = OrgUnit.objects.get(code="DEAN-SCI")

        users = {}
        for key, uname, email, name, role, scope in [
            ("admin", f"{prefix}.admin", f"admin@{domain}", "University Admin", Role.ADMIN, Scope.UNIVERSITY),
            ("registrar", f"{prefix}.registrar", f"registrar@{domain}", "Registrar Test User", Role.REGISTRAR, Scope.UNIVERSITY),
            ("oric", f"{prefix}.oric", f"oric@{domain}", "ORIC Test Officer", Role.ORIC, Scope.UNIVERSITY),
            ("hod", f"{prefix}.hod", f"hod@{domain}", "CS HoD Test User", Role.HOD, Scope.DEPARTMENT),
            ("dean", f"{prefix}.dean", f"dean@{domain}", "Dean Test User", Role.DEAN, Scope.FACULTY),
            ("vc", f"{prefix}.vc", f"vc@{domain}", "VC Test User", Role.VC, Scope.UNIVERSITY),
        ]:
            u = self.user(uname, email, tenant, name)
            self.role(u, role, scope, dept if role == Role.HOD else None)
            users[key] = u

        p_hod, _ = Post.objects.get_or_create(
            kind=PostKind.HOD, org_unit=dept,
            defaults={"title": "Chairperson — Department of Computer Science"})
        p_dean, _ = Post.objects.get_or_create(
            kind=PostKind.DEAN, org_unit=dean_office,
            defaults={"title": "Dean — Faculty of Sciences"})
        p_vc, _ = Post.objects.get_or_create(kind=PostKind.VC, org_unit=None, defaults={"title": "Vice Chancellor"})
        AuthorityAssignment.objects.create(user=users["hod"], post=p_hod, start_date=date(2022, 1, 1))
        AuthorityAssignment.objects.create(user=users["dean"], post=p_dean, start_date=date(2022, 1, 1))
        AuthorityAssignment.objects.create(user=users["vc"], post=p_vc, start_date=date(2022, 1, 1))

        program = AcademicProgram.objects.create(
            org_unit=dept, name="BS Computer Science", code="BSCS", level="BS",
            mission="Prepare graduates for ethical, evidence-based computing practice.",
            objectives="Strong computing foundations, applied research skills, teamwork and lifelong learning.")
        course = Course.objects.create(program=program, code="CS-401", title="Software Quality Assurance", credit_hours=3, level="BS")
        plo1 = ProgramLearningOutcome.objects.create(program=program, code="PLO-1", description="Apply computing knowledge to complex problems.", version="2024")
        plo2 = ProgramLearningOutcome.objects.create(program=program, code="PLO-2", description="Design and evaluate software solutions.", version="2024")
        ProgramEnrollment.objects.create(program=program, year=2025, term="FALL", enrolled=142, passed_out=35, male=82, female=60)
        ProgramEnrollment.objects.create(program=program, year=2026, term="SPRING", enrolled=151, passed_out=0, male=87, female=64)

        def employee(n, name, designation, email, gender, year):
            u = self.user(f"{prefix}.fac{n}", email, tenant, name)
            self.role(u, Role.FACULTY, Scope.SELF)
            emp = Employee.objects.create(
                user=u, p_no=f"{prefix.upper()}-{n:04d}", full_name=name,
                designation=designation, appointment_type=AppointmentType.BPS_REGULAR,
                bps_grade=19 if designation != Designation.LECTURER else 18,
                org_unit=dept, faculty=fac, date_of_birth=date(1982 + n, 2, 10),
                date_of_joining=date(2015 + n, 8, 20), retirement_or_contract_expiry=date(2045, 2, 10),
                cnic=f"100000000000{n}", official_email=email, personal_email=email,
                cell=f"0301000000{n}", gender=gender, father_name=f"Test Father {n}",
                domicile="Punjab", nationality="Pakistani", marital_status="MARRIED",
                postal_address=f"{tenant.name} faculty residences", entry_current_designation=date(2022, 7, 1),
                confirmation_date=date(2017 + n, 8, 20), tenured=True,
                bank_name="Test Bank", bank_branch="University Branch", bank_account=f"PK00TEST000000000{n}",
            )
            u.p_no = emp.p_no; u.save(update_fields=["p_no"])
            Qualification.objects.create(
                employee=emp, degree="PhD Computer Science" if designation != Designation.LECTURER else "MS Computer Science",
                degree_type="PHD" if designation != Designation.LECTURER else "MS", field="Computer Science",
                institute="Test Institute of Technology", year=2012 + year, cgpa="3.8",
                hec_attestation_ref=f"HEC-AT-{tenant.code}-{n}")
            post_label = "Assistant Professor" if designation == Designation.ASST_PROF else "Lecturer"
            Experience.objects.create(employee=emp, organization=tenant.name, post=post_label, from_date=date(2015 + n, 8, 20))
            DesignationHistory.objects.create(employee=emp, designation=designation, appointment_type=emp.appointment_type, from_date=date(2022, 7, 1))
            return emp

        emp1 = employee(1, "Dr Ayesha Test", Designation.ASST_PROF, f"faculty1@{domain}", "FEMALE", 1)
        emp2 = employee(2, "Dr Hamza Test", Designation.LECTURER, f"faculty2@{domain}", "MALE", 2)
        verifier = users["oric"]

        def verified(model, **kw):
            # Synthetic row-level evidence makes the SAR evidence gate executable
            # end-to-end; production files go through the private evidence service.
            kw.setdefault("evidence_url", f"https://evidence.example.test/{tenant.code}/{model._meta.model_name}")
            return model.objects.create(status="VERIFIED", verified_by=verifier, verified_at=timezone.now(), verifying_office="ORIC", **kw)

        pub1 = verified(Publication, employee=emp1, title=f"Verified software metrics study {tenant.code}", journal="Journal of Test Software", doi=f"10.0000/{tenant.code}.001", year=2026, impact_factor=Decimal("3.70"), hec_recognized=True, author_position="first", issn="1234-5678", hec_category="X", quartile="Q2", indexing="Scopus")
        verified(Publication, employee=emp2, title=f"Student article {tenant.code}", journal="Test Computing Letters", doi=f"10.0000/{tenant.code}.002", year=2026, impact_factor=Decimal("1.80"), hec_recognized=True, author_position="first", issn="2234-5678")
        Publication.objects.create(employee=emp1, title="Claimed machine learning paper", journal="Unverified Test Journal", doi=f"10.0000/{tenant.code}.003", year=2026, status="CLAIMED")
        Publication.objects.create(employee=emp2, title="Draft curriculum paper", year=2026, status="DRAFT")

        verified(ResearchGrant, employee=emp1, title="Test software quality grant", funding_agency="HEC NRPU", amount_million=Decimal("2.400"), role="PI", status_year="ONGOING", year=2026, grant_number=f"NRPU-{tenant.code}-001", oric_file_ref="ORIC-F-01")
        ResearchGrant.objects.create(employee=emp2, title="Claimed departmental pilot", funding_agency="Industry", amount_million=Decimal("0.700"), role="PI", year=2026, status="CLAIMED", grant_number=f"IND-{tenant.code}-001")
        verified(Project, employee=emp1, title="ORIC screened innovation project", funding_agency="Test Innovation Fund", oric_screened=True, submitted_to_funder=True, year=2026)
        verified(Patent, employee=emp1, title="Testing automation patent", kind="patent", certified=True, is_main_filer=True, year=2026, application_number=f"PK-{tenant.code}-001", filing_date=date(2025, 9, 1), certifying_body="IPO Pakistan", country="Pakistan")
        verified(Startup, employee=emp2, name="Quality automation startup", incubator="BIC", role="FOUNDER", turnover_million=Decimal("0.65"), year=2026, evidence_url="https://evidence.example.test/startup")
        verified(Award, employee=emp1, title="Best teacher test award", level="NATIONAL", body="Test University", year=2025)
        verified(Supervision, employee=emp1, student_name="Test Scholar One", level="MS", role="SUPERVISOR", produced=True, student_published_article=True, student_article=pub1, year=2026, thesis_title="Automated quality metrics", degree_program="MS Computer Science", comprehensive_date=date(2025, 5, 1), defense_date=date(2026, 4, 15), stage="COMPLETED")
        verified(Supervision, employee=emp1, student_name="Test PhD Scholar", level="PHD", role="SUPERVISOR", produced=False, year=2026, comprehensive_date=date(2026, 2, 1), stage="WRITING")
        verified(OutreachActivity, employee=emp1, kind="conference", title="Test software quality conference", role="organizer", days=2, foreign_speakers=3, national_speakers=4, date=date(2026, 3, 10), approval_ref="NTU-CONF-01", evidence_url="https://evidence.example.test/conference")
        verified(ConsultancyAgreement, employee=emp1, title="Software audit consultancy", party="Test Software House", amount_million=Decimal("0.750"), year=2026)
        verified(Technology, employee=emp2, title="Test genome accession", kind="ncbi", year=2026, ncbi_accession="NZ-TEST-01")
        verified(IndustryLinkage, employee=emp1, party="Test Software House", kind="MOU", international=False, year=2026)
        verified(InventionDisclosure, employee=emp2, title="Automated testing invention disclosure", year=2026)
        verified(ProfessionalService, employee=emp1, kind="REVIEWING", title="Journal of Test Software", detail="Reviewer, 4 manuscripts", year=2026)
        verified(FacultyDevelopment, employee=emp1, title="Outcome based education workshop", organizer="Test QEC", days=2, year=2026)

        ta = verified(TeachingAssignment, employee=emp1, course_code="CS-401", course_title="Software Quality Assurance", course=course, academic_program=program, program=program.name, level="BS", section="A", term="SPRING", year=2026, credit_hours=3, weekly_contact_hours=3, enrollment=44, feedback_score=Decimal("4.40"))
        cf = verified(CourseFile, employee=emp1, teaching_assignment=ta, program=program.name, term="SPRING", year=2026, description="Course contents, weekly breakdown, textbooks and office hours.", assessment_tools="Quizzes 10%, assignments 15%, midterm 25%, final 50%.", grading_policy="Relative grading with moderation.", exam_schedule="Midterm week 8, final week 16.", question_papers_url="https://evidence.example.test/papers", model_solutions_url="https://evidence.example.test/solutions", best_answers_url="https://evidence.example.test/best", worst_answers_url="https://evidence.example.test/worst", average_answers_url="https://evidence.example.test/avg", corrective_actions="Increase lab-based continuous assessment.", feedback_score=Decimal("4.40"), feedback_responses=39)
        verified(CourseCLO, employee=emp1, course_file=cf, teaching_assignment=ta, code="CLO1", description="Explain quality assurance processes.", taxonomy_level="Understand", plo_code="PLO-1", plo=plo1, weight_percent=Decimal("50.0"), attainment_percent=Decimal("78.0"), year=2026)
        verified(CourseCLO, employee=emp1, course_file=cf, teaching_assignment=ta, code="CLO2", description="Design test plans for software systems.", taxonomy_level="Create", plo_code="PLO-2", plo=plo2, weight_percent=Decimal("50.0"), attainment_percent=Decimal("74.0"), year=2026)

        assessment = ProgramSelfAssessment.objects.create(
            program=program, period_from=date(2025, 7, 1), period_to=date(2026, 6, 30),
            status="IN_REVIEW", program_team="Program team: HoD and faculty focal persons",
            assessment_team="QEC assessment team", executive_summary="Fabricated acceptance assessment")
        crit = AssessmentCriterionResult.objects.create(
            assessment=assessment, standard_number=1, rating="satisfactory",
            strengths="Mission and PLOs documented", weaknesses="Outcome measurement needs consistency",
            evidence_summary="PLOs and course-file attainment available in datapool")
        CorrectiveAction.objects.create(
            assessment=assessment, criterion=crit, action="Introduce standardized CLO moderation every semester",
            owner_name="HoD Computer Science", due_date=date(2026, 8, 31), status="IN_PROGRESS",
            implementation_note="Started with CS-401")
        TtsEligibilityRule.objects.create(
            designation="ASST_PROF", version="TEST-2026", min_hec_publications=1,
            min_last5_publications=1, min_post_phd_years=Decimal("2.0"), active=True)

        # Register verification map so all core activity registers have a verifier.
        for model in (Publication, ResearchGrant, Project, Patent, Startup, Award, Supervision,
                      OutreachActivity, ConsultancyAgreement, Technology, IndustryLinkage,
                      InventionDisclosure, TeachingAssignment, CourseFile, CourseCLO):
            VerificationOfficeMap.objects.get_or_create(category=model._meta.model_name, defaults={"office": "ORIC"})

        call_command("seed_canonical_datapool")

        # Per-tenant SAR template/workflow/cycle.
        call_command("seed_sar2026")
        tpl = FormTemplate.objects.get(doc_type="SAR", version=1)
        wf = WorkflowDefinition.objects.create(name=f"SAR chain {tenant.name}", doc_type="SAR", version=1)
        WorkflowStage.objects.create(
            definition=wf, key="hod_review", label="HoD verification & G1", order=1,
            assignee_strategy=AssigneeStrategy.AUTHORITY_OF_ORG, post_kind=PostKind.HOD,
            allowed_actions=[StageAction.VERIFY, StageAction.SCORE, StageAction.RETURN, StageAction.FORWARD],
            sla_days=7, status_hint="HOD_REVIEW")
        WorkflowStage.objects.create(
            definition=wf, key="dean_review", label="Dean verification & G2", order=2,
            assignee_strategy=AssigneeStrategy.AUTHORITY_OF_FACULTY, post_kind=PostKind.DEAN,
            allowed_actions=[StageAction.VERIFY, StageAction.SCORE, StageAction.RETURN, StageAction.FORWARD],
            sla_days=7, status_hint="DEAN_REVIEW")
        WorkflowStage.objects.create(
            definition=wf, key="vc_review", label="VC approval & lock", order=3,
            assignee_strategy=AssigneeStrategy.ROLE, role=Role.VC, is_final=True,
            allowed_actions=[StageAction.APPROVE, StageAction.SCORE, StageAction.RETURN], status_hint="VC_REVIEW")
        RoutingRule.objects.create(doc_type="SAR", definition=wf, priority=100)
        cycle = EvaluationCycle.objects.create(
            name="SAR Acceptance 2026", template=tpl,
            period_from=date(2026, 1, 1), period_to=date(2026, 12, 31), status="OPEN")
        today = timezone.now().date()
        for key, label, days in [("faculty", "Faculty submission", 20), ("hod_review", "HoD verification", 30), ("dean_review", "Dean verification", 40), ("vc_review", "VC approval", 50)]:
            CycleDeadline.objects.create(cycle=cycle, stage_key=key, label=label, due_date=today + timedelta(days=days), allow_late=True)
        SAR.objects.create(cycle=cycle, employee=emp1, status=SARStatus.DRAFT)
        SAR.objects.create(cycle=cycle, employee=emp2, status=SARStatus.DRAFT)
        self.stdout.write(f"{tenant.code}: seeded")
