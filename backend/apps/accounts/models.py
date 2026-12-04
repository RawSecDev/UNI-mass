import secrets

from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

from apps.core.models import TimeStampedModel, TenantModel


class User(AbstractUser):
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    tenant = models.ForeignKey(
        "core.Tenant", null=True, blank=True, on_delete=models.CASCADE, related_name="users"
    )  # null = platform-level account (PLATFORM_ADMIN)
    p_no = models.CharField("employee number", max_length=20, null=True, blank=True)
    phone = models.CharField(max_length=32, blank=True)
    totp_secret = models.CharField(max_length=64, blank=True)
    totp_enabled = models.BooleanField(default=False)
    is_active_account = models.BooleanField(default=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def __str__(self):
        return self.get_full_name() or self.email


class Role(models.TextChoices):
    PLATFORM_ADMIN = "PLATFORM_ADMIN", "Platform Owner"
    FACULTY = "FACULTY", "Faculty / Staff"
    HOD = "HOD", "HoD / Chairman / Director"
    PRINCIPAL = "PRINCIPAL", "Principal (constituent)"
    DEAN = "DEAN", "Dean"
    ORIC = "ORIC", "ORIC Officer"
    VC = "VC", "Vice Chancellor"
    REGISTRAR = "REGISTRAR", "Registrar / HR"
    ADMIN = "ADMIN", "System Administrator"
    AUDITOR = "AUDITOR", "Auditor"
    GRIEVANCE = "GRIEVANCE", "Grievance Committee"
    LAB_CLIENT = "LAB_CLIENT", "Lab Client"


class Scope(models.TextChoices):
    SELF = "SELF", "Self"
    DEPARTMENT = "DEPARTMENT", "Department"
    FACULTY = "FACULTY", "Faculty"
    CAMPUS = "CAMPUS", "Campus"
    UNIVERSITY = "UNIVERSITY", "University"


class UserRole(TenantModel):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="roles")
    role = models.CharField(max_length=20, choices=Role.choices)
    scope = models.CharField(max_length=20, choices=Scope.choices, default=Scope.SELF)
    org_unit = models.ForeignKey(
        "org.OrgUnit", null=True, blank=True, on_delete=models.SET_NULL
    )

    class Meta:
        unique_together = ("user", "role", "org_unit")

    def __str__(self):
        return f"{self.user} · {self.role}@{self.scope}"


class ClaimStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    OTP_SENT = "OTP_SENT", "OTP Sent"
    VERIFIED = "VERIFIED", "Verified"
    REJECTED = "REJECTED", "Rejected"
    COMPLETED = "COMPLETED", "Completed"


class AccountClaimRequest(TenantModel):
    p_no = models.CharField(max_length=20)
    cnic = models.CharField(max_length=15)
    email = models.EmailField()
    status = models.CharField(
        max_length=12, choices=ClaimStatus.choices, default=ClaimStatus.PENDING
    )
    rejection_reason = models.TextField(blank=True)
    attempts = models.PositiveIntegerField(default=0)
    ip_address = models.GenericIPAddressField(null=True, blank=True)


class OTPChallenge(TenantModel):
    claim = models.ForeignKey(
        AccountClaimRequest, on_delete=models.CASCADE, related_name="otps"
    )
    code = models.CharField(max_length=8)
    channel = models.CharField(max_length=10, default="EMAIL")
    expires_at = models.DateTimeField()
    consumed = models.BooleanField(default=False)

    @classmethod
    def issue(cls, claim, ttl_minutes=10, channel="EMAIL"):
        return cls.objects.create(
            claim=claim,
            code=f"{secrets.randbelow(10**6):06d}",
            channel=channel,
            expires_at=timezone.now() + timezone.timedelta(minutes=ttl_minutes),
        )

    @property
    def valid(self):
        return not self.consumed and timezone.now() < self.expires_at


DUTY_HOURS = 8


class AttendanceRecord(TenantModel):
    """Daily presence — employee marks 'present' on login; duty is DUTY_HOURS."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance"
    )
    date = models.DateField(default=timezone.localdate)
    check_in = models.DateTimeField(default=timezone.now)
    check_out = models.DateTimeField(null=True, blank=True)
    note = models.CharField(max_length=120, blank=True)

    class Meta:
        unique_together = ("user", "date")
        ordering = ["-date"]

    @property
    def duty_end(self):
        return self.check_in + timezone.timedelta(hours=DUTY_HOURS)

    def __str__(self):
        return f"{self.user} · {self.date}"
