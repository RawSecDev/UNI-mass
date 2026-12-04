import uuid

from django.db import models

from .tenancy import TenantManager, get_current_tenant


class TimeStampedModel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Tenant(TimeStampedModel):
    """A subscribed university — the SaaS tenant. Every datapool row belongs to one."""

    class Status(models.TextChoices):
        TRIAL = "TRIAL", "Trial"
        ACTIVE = "ACTIVE", "Active"
        SUSPENDED = "SUSPENDED", "Suspended"
        EXPIRED = "EXPIRED", "Expired"

    name = models.CharField(max_length=200)
    code = models.SlugField(max_length=40, unique=True)
    logo = models.ImageField(upload_to="tenant-logos/", null=True, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.TRIAL)
    plan = models.CharField(max_length=40, blank=True)  # trial/basic/pro/enterprise — track-only in v1
    subscription_expires = models.DateField(null=True, blank=True)
    contact_email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class TenantModel(TimeStampedModel):
    """Abstract base for every tenant-scoped row. Nullable in schema (platform-level
    rows and User are legitimate exceptions) but provisioning invariants treat a null
    tenant on data rows as invalid. `objects` auto-filters per request tenant;
    `all_objects` is the deliberate escape hatch."""

    tenant = models.ForeignKey(
        "core.Tenant", null=True, blank=True, on_delete=models.CASCADE, related_name="%(class)ss"
    )

    objects = TenantManager()
    all_objects = models.Manager()

    class Meta:
        abstract = True

    def save(self, *args, **kwargs):
        if self.tenant_id is None:
            current = get_current_tenant()
            if current is not None:
                self.tenant = current
        super().save(*args, **kwargs)


class TenantSetting(TimeStampedModel):
    key = models.CharField(max_length=100, unique=True)
    value = models.JSONField(default=dict, blank=True)

    def __str__(self):
        return self.key


class QuoteRequest(TimeStampedModel):
    """A university asking for a subscription — replaces self-service signup.
    Platform-level (no tenant): the sales pipeline of the SaaS itself."""

    class Status(models.TextChoices):
        NEW = "NEW", "New"
        CONTACTED = "CONTACTED", "Contacted"
        NEGOTIATING = "NEGOTIATING", "Negotiating"
        CLOSED = "CLOSED", "Closed"
        REJECTED = "REJECTED", "Rejected"

    university_name = models.CharField(max_length=200)
    contact_name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=40, blank=True)
    faculty_count = models.PositiveIntegerField(null=True, blank=True)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=14, choices=Status.choices, default=Status.NEW)
    notes = models.TextField(blank=True)  # owner's private notes

    def __str__(self):
        return f"{self.university_name} ({self.status})"


class ReportSchedule(TimeStampedModel):
    """Owner-scheduled SAR publication run. `publish_due_reports` (cron/celery beat)
    materializes due rows through the same generation path as manual publish."""
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        RUNNING = "RUNNING", "Running"
        DONE = "DONE", "Done"
        FAILED = "FAILED", "Failed"

    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, related_name="report_schedules")
    cycle = models.ForeignKey("sar.EvaluationCycle", on_delete=models.CASCADE, related_name="report_schedules")
    run_at = models.DateTimeField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    last_run_at = models.DateTimeField(null=True, blank=True)
    result = models.JSONField(default=dict, blank=True)
    error = models.TextField(blank=True)
    created_by = models.ForeignKey(
        "accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
