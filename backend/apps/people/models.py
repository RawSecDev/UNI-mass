from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel, TenantModel


class AppointmentType(models.TextChoices):
    BPS_REGULAR = "BPS_REGULAR", "BPS (Regular)"
    BPS_PROBATION = "BPS_PROBATION", "BPS (Probation)"
    TENURED = "TENURED", "Tenured"
    TTS = "TTS", "TTS"


class Designation(models.TextChoices):
    LECTURER = "LECTURER", "Lecturer"
    ASST_PROF = "ASST_PROF", "Assistant Professor"
    ASSOC_PROF = "ASSOC_PROF", "Associate Professor"
    PROFESSOR = "PROFESSOR", "Professor"
    OTHER_STAFF = "OTHER_STAFF", "Other Staff"


class FieldSource(models.TextChoices):
    MASTER = "MASTER", "Master record"
    SELF = "SELF", "Self-entered"
    HR_VERIFIED = "HR_VERIFIED", "HR verified"


class Employee(TenantModel):
    """The single source of truth for a person — fields from the UAF salary slip + SAR header."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="employee",
    )
    p_no = models.CharField("P.No", max_length=20)
    full_name = models.CharField(max_length=200)
    designation = models.CharField(max_length=20, choices=Designation.choices)
    appointment_type = models.CharField(
        max_length=20, choices=AppointmentType.choices, default=AppointmentType.BPS_REGULAR
    )
    bps_grade = models.PositiveSmallIntegerField(null=True, blank=True)
    org_unit = models.ForeignKey(
        "org.OrgUnit", null=True, blank=True, on_delete=models.SET_NULL, related_name="employees"
    )
    faculty = models.ForeignKey(
        "org.Faculty", null=True, blank=True, on_delete=models.SET_NULL, related_name="employees"
    )
    date_of_birth = models.DateField(null=True, blank=True)
    date_of_joining = models.DateField(null=True, blank=True)
    retirement_or_contract_expiry = models.DateField(null=True, blank=True)
    cnic = models.CharField(max_length=15, blank=True)  # encrypted at rest in prod
    ntn = models.CharField(max_length=20, blank=True)
    vpf_no = models.CharField(max_length=20, blank=True)
    ecr_no = models.CharField(max_length=20, blank=True)
    official_email = models.EmailField(blank=True)
    personal_email = models.EmailField(blank=True)
    cell = models.CharField(max_length=32, blank=True)
    bank_name = models.CharField(max_length=120, blank=True)
    bank_branch = models.CharField(max_length=120, blank=True)
    bank_account = models.CharField(max_length=40, blank=True)  # encrypted at rest in prod
    photo = models.ImageField(upload_to="photos/", null=True, blank=True)
    source = models.CharField(max_length=15, choices=FieldSource.choices, default=FieldSource.MASTER)
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="verified_employees",
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tenant", "p_no"], name="uniq_pno_per_tenant")
        ]

    @property
    def length_of_service(self):
        """Years+months in service — computed, never typed."""
        from dateutil.relativedelta import relativedelta
        from django.utils import timezone
        if not self.date_of_joining:
            return None
        delta = relativedelta(timezone.now().date(), self.date_of_joining)
        return f"{delta.years} years {delta.months} months"

    def __str__(self):
        return f"{self.p_no} · {self.full_name}"


class Qualification(TenantModel):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="qualifications")
    degree = models.CharField(max_length=150)
    field = models.CharField(max_length=150, blank=True)
    institute = models.CharField(max_length=200, blank=True)
    country = models.CharField(max_length=80, blank=True)
    year = models.PositiveIntegerField(null=True, blank=True)
    grade = models.CharField(max_length=40, blank=True)


class Experience(TenantModel):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="experiences")
    organization = models.CharField(max_length=200)
    post = models.CharField(max_length=150)
    from_date = models.DateField(null=True, blank=True)
    to_date = models.DateField(null=True, blank=True)


class DesignationHistory(TenantModel):
    """Drives 'year on TTS/BPS in current designation' + proportionate-year SAR rules."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="designation_history")
    designation = models.CharField(max_length=20, choices=Designation.choices)
    appointment_type = models.CharField(max_length=20, choices=AppointmentType.choices)
    from_date = models.DateField()
    to_date = models.DateField(null=True, blank=True)


class Training(TenantModel):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="trainings")
    title = models.CharField(max_length=200)
    organizer = models.CharField(max_length=200, blank=True)
    from_date = models.DateField(null=True, blank=True)
    to_date = models.DateField(null=True, blank=True)


class ProfileChangeRequest(TenantModel):
    """Master-owned fields can't be self-edited; they go through HR."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="change_requests")
    field = models.CharField(max_length=60)
    old_value = models.TextField(blank=True)
    new_value = models.TextField(blank=True)
    reason = models.TextField(blank=True)
    approved = models.BooleanField(null=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    decided_at = models.DateTimeField(null=True, blank=True)
