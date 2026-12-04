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
