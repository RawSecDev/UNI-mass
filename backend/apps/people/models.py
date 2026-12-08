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
    DIRECTOR = "DIRECTOR", "Director"
    DEPUTY_DIRECTOR = "DEPUTY_DIRECTOR", "Deputy Director"
    ASSIST_DIRECTOR = "ASSIST_DIRECTOR", "Assistant Director"
    MANAGER = "MANAGER", "Manager"
    RESEARCH_OFFICER = "RESEARCH_OFFICER", "Research Officer"
    RESEARCH_ASSOC = "RESEARCH_ASSOC", "Research Associate"
    RESEARCH_ASST = "RESEARCH_ASST", "Research Assistant"
    COMM_SPECIALIST = "COMM_SPECIALIST", "Publication / Communication Specialist"
    REGISTRAR = "REGISTRAR", "Registrar"
    DEPUTY_REGISTRAR = "DEPUTY_REGISTRAR", "Deputy Registrar"
    ASSIST_REGISTRAR = "ASSIST_REGISTRAR", "Assistant Registrar"
    TREASURER = "TREASURER", "Treasurer"
    CONTROLLER_EXAM = "CONTROLLER_EXAM", "Controller of Examinations"
    ADMIN_OFFICER = "ADMIN_OFFICER", "Administrative Officer"
    ADMIN_ASSISTANT = "ADMIN_ASSISTANT", "Administrative Assistant"
    ACCOUNTANT = "ACCOUNTANT", "Accountant"
    OFFICE_ASSISTANT = "OFFICE_ASSISTANT", "Office Assistant"
    SUPERINTENDENT = "SUPERINTENDENT", "Office Superintendent"
    DATA_OPERATOR = "DATA_OPERATOR", "Data Entry Operator"
    LAB_ENGINEER = "LAB_ENGINEER", "Lab Engineer"
    TECHNICIAN = "TECHNICIAN", "Technician"
    LAB_ASSISTANT = "LAB_ASSISTANT", "Lab Assistant"
    OTHER_STAFF = "OTHER_STAFF", "Other Staff"


ACADEMIC_DESIGNATIONS = (
    Designation.LECTURER,
    Designation.ASST_PROF,
    Designation.ASSOC_PROF,
    Designation.PROFESSOR,
)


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
    # Domain 1 — HEC HES faculty detail + multi-report identity depth
    gender = models.CharField(max_length=10, blank=True)  # MALE / FEMALE / OTHER
    father_name = models.CharField(max_length=200, blank=True)
    domicile = models.CharField(max_length=100, blank=True)
    nationality = models.CharField(max_length=80, blank=True, default="Pakistani")
    marital_status = models.CharField(max_length=15, blank=True)
    postal_address = models.TextField(blank=True)
    entry_current_designation = models.DateField(null=True, blank=True)  # SAR header + TTS thresholds
    confirmation_date = models.DateField(null=True, blank=True)  # probation/tenure tracking
    tenured = models.BooleanField(default=False)
    orcid = models.CharField(max_length=25, blank=True, db_index=True)  # auto-harvest key
    google_scholar_id = models.CharField(max_length=40, blank=True)
    scopus_id = models.CharField(max_length=40, blank=True)
    wos_researcher_id = models.CharField(max_length=40, blank=True)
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


class ProfileVerificationStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    CLAIMED = "CLAIMED", "Claimed"
    QUERIED = "QUERIED", "Queried"
    VERIFIED = "VERIFIED", "Verified"
    REJECTED = "REJECTED", "Rejected"
    SUPERSEDED = "SUPERSEDED", "Superseded"


class VerifiedProfileModel(TenantModel):
    """Verification/version envelope for profile-domain records. Verified rows are
    immutable at the application layer: corrections create a superseding draft."""
    status = models.CharField(max_length=12, choices=ProfileVerificationStatus.choices,
                              default=ProfileVerificationStatus.DRAFT)
    verification_note = models.TextField(blank=True)
    verified_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name="+")
    verified_at = models.DateTimeField(null=True, blank=True)
    verified_payload_hash = models.CharField(max_length=64, blank=True)
    supersedes = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL,
                                   related_name="superseding_versions")
    superseded_by = models.OneToOneField("self", null=True, blank=True, on_delete=models.SET_NULL,
                                         related_name="superseded_version")

    class Meta:
        abstract = True

    _envelope_fields = {
        "id", "tenant", "created_at", "updated_at", "status", "verification_note",
        "verified_by", "verified_at", "verified_payload_hash", "supersedes", "superseded_by",
    }

    def payload_dict(self):
        return {
            (f.attname if f.is_relation else f.name): getattr(self, f.attname if f.is_relation else f.name)
            for f in self._meta.fields if f.name not in self._envelope_fields
        }

    def compute_payload_hash(self):
        import hashlib, json
        return hashlib.sha256(json.dumps(self.payload_dict(), sort_keys=True, default=str).encode()).hexdigest()

    def save(self, *args, **kwargs):
        from django.core.exceptions import ValidationError
        if self.pk:
            old = type(self).all_objects.filter(pk=self.pk).first()
            if (old and old.status == ProfileVerificationStatus.VERIFIED and
                    self.status == ProfileVerificationStatus.VERIFIED and
                    old.verified_payload_hash and self.compute_payload_hash() != old.verified_payload_hash):
                raise ValidationError("Verified profile records are immutable. Create a superseding amendment.")
        super().save(*args, **kwargs)

    def verify(self, user, note=""):
        from django.utils import timezone
        self.status = ProfileVerificationStatus.VERIFIED
        self.verification_note = note
        self.verified_by = user
        self.verified_at = timezone.now()
        self.verified_payload_hash = self.compute_payload_hash()
        self.save()

    def amendment(self):
        """Return an unsaved editable draft superseding this verified row."""
        clone = type(self)()
        for key, value in self.payload_dict().items():
            setattr(clone, key, value)  # keys are FK attnames such as employee_id
        clone.status = ProfileVerificationStatus.DRAFT
        clone.supersedes = self
        return clone


class Qualification(VerifiedProfileModel):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="qualifications")
    degree = models.CharField(max_length=150)
    field = models.CharField(max_length=150, blank=True)
    institute = models.CharField(max_length=200, blank=True)
    country = models.CharField(max_length=80, blank=True)
    year = models.PositiveIntegerField(null=True, blank=True)
    grade = models.CharField(max_length=40, blank=True)
    degree_type = models.CharField(max_length=10, blank=True)  # BS/MS/MPHIL/PHD/POSTDOC — HEC vocabulary
    start_year = models.PositiveIntegerField(null=True, blank=True)
    thesis_title = models.CharField(max_length=400, blank=True)
    cgpa = models.CharField(max_length=10, blank=True)
    distinction = models.CharField(max_length=100, blank=True)  # medal/distinction
    hec_recognized = models.BooleanField(default=True)
    hec_attestation_ref = models.CharField(max_length=100, blank=True)  # HES mandatory
    postdoc = models.BooleanField(default=False)
    postdoc_months = models.PositiveSmallIntegerField(null=True, blank=True)  # TTS Assoc-Prof requirement


class Experience(VerifiedProfileModel):
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="experiences")
    organization = models.CharField(max_length=200)
    post = models.CharField(max_length=150)
    from_date = models.DateField(null=True, blank=True)
    to_date = models.DateField(null=True, blank=True)
    nature = models.CharField(max_length=15, blank=True)  # TEACHING_RESEARCH / PROFESSIONAL
    hec_recognized = models.BooleanField(default=True)
    full_time = models.BooleanField(default=True)
    scale = models.CharField(max_length=20, blank=True)


class DesignationHistory(VerifiedProfileModel):
    """Drives 'year on TTS/BPS in current designation' + proportionate-year SAR rules."""
    employee = models.ForeignKey(Employee, on_delete=models.CASCADE, related_name="designation_history")
    designation = models.CharField(max_length=20, choices=Designation.choices)
    appointment_type = models.CharField(max_length=20, choices=AppointmentType.choices)
    from_date = models.DateField()
    to_date = models.DateField(null=True, blank=True)


class Training(VerifiedProfileModel):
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
