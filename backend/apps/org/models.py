from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel, TenantModel


class Campus(TenantModel):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20)
    is_main = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uniq_campus_code_per_tenant")
        ]

    def __str__(self):
        return self.name


class Faculty(TenantModel):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20)
    campus = models.ForeignKey(Campus, on_delete=models.PROTECT, related_name="faculties")

    class Meta:
        verbose_name_plural = "faculties"
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uniq_faculty_code_per_tenant")
        ]

    def __str__(self):
        return self.name


class OrgUnitKind(models.TextChoices):
    DEPARTMENT = "DEPARTMENT", "Department"
    INSTITUTE = "INSTITUTE", "Institute"
    CENTRE = "CENTRE", "Centre"
    COLLEGE = "COLLEGE", "Constituent College"
    SUB_CAMPUS = "SUB_CAMPUS", "Sub-Campus"
    OFFICE = "OFFICE", "Office / Directorate"


class OrgUnit(TenantModel):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=30)
    kind = models.CharField(max_length=20, choices=OrgUnitKind.choices)
    faculty = models.ForeignKey(
        Faculty, null=True, blank=True, on_delete=models.SET_NULL, related_name="units"
    )
    parent = models.ForeignKey(
        "self", null=True, blank=True, on_delete=models.SET_NULL, related_name="children"
    )
    is_constituent = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "code"], name="uniq_orgunit_code_per_tenant")
        ]

    def __str__(self):
        return self.name


class PostKind(models.TextChoices):
    HOD = "HOD", "HoD / Chairman / Director"
    PRINCIPAL = "PRINCIPAL", "Principal"
    DEAN = "DEAN", "Dean"
    ORIC_HEAD = "ORIC_HEAD", "Director ORIC"
    VC = "VC", "Vice Chancellor"
    INCHARGE = "INCHARGE", "In-charge / Additional Director"
    OTHER = "OTHER", "Other authority"


class Post(TenantModel):
    title = models.CharField(max_length=150)
    kind = models.CharField(max_length=20, choices=PostKind.choices)
    org_unit = models.ForeignKey(
        OrgUnit, null=True, blank=True, on_delete=models.CASCADE, related_name="posts"
    )

    def __str__(self):
        return f"{self.title} ({self.org_unit or 'university-wide'})"


class AuthorityAssignment(TenantModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="authority_posts"
    )
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="holders")
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_officiating = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["post"], condition=models.Q(end_date__isnull=True), name="one_holder_per_post"
            )
        ]

    def __str__(self):
        return f"{self.user} → {self.post}"


class AdminAssignment(TenantModel):
    """Non-academic / department-level assignments (SAR Category F2–F4)."""
    employee = models.ForeignKey(
        "people.Employee", on_delete=models.CASCADE, related_name="admin_assignments"
    )
    title = models.CharField(max_length=200)
    tier = models.PositiveSmallIntegerField(default=1)  # 1 short-term · 2 co-advisor/dept · 3 society · 4 deputy · 6 principal officer
    dept_level = models.BooleanField(default=False)     # Dean/Chairman-assigned ≥8mo
    months = models.PositiveSmallIntegerField(default=0)
    year = models.PositiveIntegerField()
    status = models.CharField(max_length=10, default="VERIFIED")  # DRAFT/CLAIMED/VERIFIED/REJECTED

    def __str__(self):
        return f"{self.title} ({self.employee.p_no})"


class Delegation(TenantModel):
    from_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="delegations_given"
    )
    to_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="delegations_received"
    )
    reason = models.CharField(max_length=300)
    from_date = models.DateField()
    to_date = models.DateField()
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.from_user} ⇒ {self.to_user}"


class AcademicProgram(TenantModel):
    """A degree program — required for QEC/PREE/HES reporting."""
    LEVELS = [("BS", "BS / undergraduate"), ("MS", "MS / MPhil"), ("PHD", "PhD"), ("DIPLOMA", "Diploma/Certificate")]
    org_unit = models.ForeignKey(OrgUnit, on_delete=models.PROTECT, related_name="programs")
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=40)
    level = models.CharField(max_length=12, choices=LEVELS, default="BS")
    mission = models.TextField(blank=True)
    objectives = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "code"], name="uniq_program_code_per_tenant")]

    def __str__(self):
        return self.name


class Course(TenantModel):
    """Canonical course identity; TeachingAssignment is the per-semester offering."""
    program = models.ForeignKey(AcademicProgram, null=True, blank=True, on_delete=models.SET_NULL, related_name="courses")
    code = models.CharField(max_length=30)
    title = models.CharField(max_length=300)
    credit_hours = models.DecimalField(max_digits=4, decimal_places=1, default=3)
    level = models.CharField(max_length=10, default="BS")
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "program", "code"], name="uniq_course_code_per_program")]

    def __str__(self):
        return f"{self.code} — {self.title}"


class ProgramLearningOutcome(TenantModel):
    program = models.ForeignKey(AcademicProgram, on_delete=models.CASCADE, related_name="plos")
    code = models.CharField(max_length=30)
    description = models.TextField()
    version = models.CharField(max_length=30, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "program", "code", "version"], name="uniq_plo_per_program_version")]

    def __str__(self):
        return f"{self.program.code} {self.code}"


class ProgramEnrollment(TenantModel):
    """Aggregate student-count register — institutional offices enter these
    per term; individual student records are deliberately out of scope."""
    TERMS = [("SPRING", "Spring"), ("FALL", "Fall"), ("SUMMER", "Summer"), ("ANNUAL", "Annual")]
    program = models.ForeignKey(AcademicProgram, on_delete=models.CASCADE, related_name="enrollments")
    year = models.PositiveIntegerField()
    term = models.CharField(max_length=10, choices=TERMS, default="ANNUAL")
    enrolled = models.PositiveIntegerField(default=0)
    passed_out = models.PositiveIntegerField(default=0)
    male = models.PositiveIntegerField(default=0)
    female = models.PositiveIntegerField(default=0)
    phd_enrolled = models.PositiveIntegerField(default=0)
    ms_enrolled = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "program", "year", "term"], name="uniq_enrollment_program_term")]


class ProgramSelfAssessment(TenantModel):
    """QEC/PREE self-assessment master record per program/cycle."""
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        IN_REVIEW = "IN_REVIEW", "In review"
        APPROVED = "APPROVED", "Approved"
        CLOSED = "CLOSED", "Closed"
    program = models.ForeignKey(AcademicProgram, on_delete=models.CASCADE, related_name="self_assessments")
    period_from = models.DateField()
    period_to = models.DateField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT)
    program_team = models.TextField(blank=True)
    assessment_team = models.TextField(blank=True)
    executive_summary = models.TextField(blank=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "program", "period_from", "period_to"], name="uniq_sa_program_period")]


class AssessmentCriterionResult(TenantModel):
    """One row per PREE standard (1-8) in a program self-assessment."""
    assessment = models.ForeignKey(ProgramSelfAssessment, on_delete=models.CASCADE, related_name="criteria")
    standard_number = models.PositiveSmallIntegerField()
    standard_title = models.CharField(max_length=180, blank=True)
    rating = models.CharField(max_length=20, blank=True)  # strong/satisfactory/weak
    strengths = models.TextField(blank=True)
    weaknesses = models.TextField(blank=True)
    evidence_summary = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "assessment", "standard_number"], name="uniq_sa_standard")]


class CorrectiveAction(TenantModel):
    assessment = models.ForeignKey(ProgramSelfAssessment, on_delete=models.CASCADE, related_name="corrective_actions")
    criterion = models.ForeignKey(AssessmentCriterionResult, null=True, blank=True, on_delete=models.SET_NULL, related_name="actions")
    action = models.TextField()
    owner_name = models.CharField(max_length=150, blank=True)
    due_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=12, default="OPEN")  # OPEN/IN_PROGRESS/DONE/BLOCKED
    implementation_note = models.TextField(blank=True)
    closure_evidence_url = models.URLField(blank=True)


class TtsEligibilityRule(TenantModel):
    """Configurable TTS evidence thresholds by designation/discipline version.
    Rules are data, not constants, because HEC/discipline criteria change."""
    designation = models.CharField(max_length=30)  # matches people.Designation values
    discipline = models.CharField(max_length=120, blank=True)  # blank = default/all disciplines
    version = models.CharField(max_length=40, default="HEC-TTS-v2")
    min_hec_publications = models.PositiveSmallIntegerField(default=0)
    min_last5_publications = models.PositiveSmallIntegerField(default=0)
    min_post_phd_years = models.DecimalField(max_digits=4, decimal_places=1, default=0)
    min_postdoc_months = models.PositiveSmallIntegerField(default=0)
    min_phd_produced = models.PositiveSmallIntegerField(default=0)
    min_ms_produced = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        constraints = [models.UniqueConstraint(
            fields=["tenant", "designation", "discipline", "version"],
            name="uniq_tts_rule_scope")]

    def __str__(self):
        return f"{self.designation} {self.discipline or 'all'} ({self.version})"
