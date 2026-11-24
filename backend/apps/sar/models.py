from django.conf import settings
from django.contrib.contenttypes.fields import GenericRelation
from django.db import models

from apps.core.models import TimeStampedModel


class CycleStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    OPEN = "OPEN", "Open"
    CLOSED = "CLOSED", "Closed"
    LOCKED = "LOCKED", "Locked"


class EvaluationCycle(TimeStampedModel):
    name = models.CharField(max_length=60)  # e.g. "SAR 2026"
    template = models.ForeignKey("forms.FormTemplate", on_delete=models.PROTECT)
    period_from = models.DateField()
    period_to = models.DateField()
    status = models.CharField(max_length=8, choices=CycleStatus.choices, default=CycleStatus.DRAFT)

    def __str__(self):
        return self.name


class CycleDeadline(TimeStampedModel):
    """Faculty≤Jan10 → HoD≤Jan20 → Dean≤Jan31 — cycle config, not code."""
    cycle = models.ForeignKey(EvaluationCycle, on_delete=models.CASCADE, related_name="deadlines")
    stage_key = models.CharField(max_length=40)
    label = models.CharField(max_length=120)
    due_date = models.DateField()
    allow_late = models.BooleanField(default=False)


class GradeBand(TimeStampedModel):
    """Overall assessment bands (percent). Boundary cells flagged ⚠ in plan §9.10."""
    template = models.ForeignKey("forms.FormTemplate", on_delete=models.CASCADE, related_name="grade_bands")
    applies_to_designations = models.JSONField(default=list)  # e.g. ["LECTURER","ASST_PROF"]
    label = models.CharField(max_length=40)  # Unsatisfactory/Fair/.../Outstanding
    min_pct = models.DecimalField(max_digits=5, decimal_places=2)
    max_pct = models.DecimalField(max_digits=5, decimal_places=2)


class IncrementRule(TimeStampedModel):
    """BPS 50/55/60/65 · TTS 60(yr1-2)/70/75/80; appreciation ≥80/85; extra ≥90/95."""
    template = models.ForeignKey("forms.FormTemplate", on_delete=models.CASCADE, related_name="increment_rules")
    appointment_type = models.CharField(max_length=20)          # BPS_* | TTS
    designation = models.CharField(max_length=20)
    year_min = models.PositiveSmallIntegerField(null=True, blank=True)
    year_max = models.PositiveSmallIntegerField(null=True, blank=True)
    increment_threshold = models.DecimalField(max_digits=5, decimal_places=2)
    appreciation_threshold = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    extra_increment_threshold = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)


class SARStatus(models.TextChoices):
    DRAFT = "DRAFT", "Draft"
    SUBMITTED = "SUBMITTED", "Submitted by faculty"
    HOD_REVIEW = "HOD_REVIEW", "With HoD"
    DEAN_REVIEW = "DEAN_REVIEW", "With Dean"
    VC_REVIEW = "VC_REVIEW", "With Vice-Chancellor"
    LOCKED = "LOCKED", "Locked"
    RETURNED = "RETURNED", "Returned"
    REOPENED = "REOPENED", "Reopened"
    DISQUALIFIED = "DISQUALIFIED", "Disqualified (wrong claims)"


class SAR(TimeStampedModel):
    cycle = models.ForeignKey(EvaluationCycle, on_delete=models.PROTECT, related_name="sars")
    employee = models.ForeignKey("people.Employee", on_delete=models.PROTECT, related_name="sars")
    status = models.CharField(max_length=14, choices=SARStatus.choices, default=SARStatus.DRAFT)
    version = models.PositiveIntegerField(default=1)
    total_claimed = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    total_verified = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    pen_picture_total = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    grade_label = models.CharField(max_length=40, blank=True)
    increment_eligible = models.BooleanField(null=True)
    appreciation_letter = models.BooleanField(default=False)
    extra_increment = models.BooleanField(default=False)
    disqualified = models.BooleanField(default=False)
    disqualification_reason = models.TextField(blank=True)
    workflow_instance = models.ForeignKey(
        "workflow.WorkflowInstance", null=True, blank=True, on_delete=models.SET_NULL
    )
    submitted_at = models.DateTimeField(null=True, blank=True)
    locked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("cycle", "employee", "version")

    def __str__(self):
        return f"SAR {self.cycle} · {self.employee}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        # lock → freeze a tamper-evident snapshot (once)
        if self.status == SARStatus.LOCKED and not self.snapshots.exists():
            from .dossier import snapshot_sar
            snapshot_sar(self)
        # lock → record the year in the 5-year performance track
        if self.status == SARStatus.LOCKED:
            total = self.total_verified if self.total_verified is not None else self.total_claimed
            SARPerformanceYear.objects.update_or_create(
                employee=self.employee, year=self.cycle.period_to.year,
                defaults={"total_marks": total, "source": "SYSTEM"},
            )


class SARValue(TimeStampedModel):
    """One claimed row: parameter → value/count + evidence links."""
    sar = models.ForeignKey(SAR, on_delete=models.CASCADE, related_name="values")
    parameter = models.ForeignKey("forms.FormParameter", on_delete=models.PROTECT)
    number = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    amount_million = models.DecimalField(max_digits=10, decimal_places=3, null=True, blank=True)
    option_value = models.CharField(max_length=200, blank=True)
    text = models.TextField(blank=True)
    rows = models.JSONField(default=list, blank=True)  # record refs [{model,id,title}]
    claimed_score = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    source = models.CharField(max_length=12, default="MANUAL")  # MANUAL | PREFILLED
    verified_score = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    verifier_comment = models.CharField(max_length=300, blank=True)
    links = GenericRelation("evidence.EvidenceLink")


class PenPicture(TimeStampedModel):
    """Authority-written only; confidential — never visible to the subject."""
    sar = models.ForeignKey(SAR, on_delete=models.CASCADE, related_name="pen_pictures")
    stage_key = models.CharField(max_length=8)  # G1 | G2 | G3 | G (VC for Professors)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    comments = models.TextField(blank=True)
    marks = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)


class SARSnapshot(TimeStampedModel):
    sar = models.ForeignKey(SAR, on_delete=models.CASCADE, related_name="snapshots")
    data = models.JSONField()  # values, scores, file hashes, stage actions, template version
    sha256 = models.CharField(max_length=64)
    locked_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)


class ReopenRequest(TimeStampedModel):
    sar = models.ForeignKey(SAR, on_delete=models.CASCADE, related_name="reopen_requests")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reason = models.TextField()
    approved = models.BooleanField(null=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="reopen_decisions",
    )


class SARPerformanceYear(TimeStampedModel):
    """5-year performance track (locked SARs or legacy import)."""
    employee = models.ForeignKey("people.Employee", on_delete=models.CASCADE, related_name="sar_track")
    year = models.PositiveIntegerField()
    total_marks = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    source = models.CharField(max_length=20, default="SYSTEM")  # SYSTEM | LEGACY

    class Meta:
        unique_together = ("employee", "year")


class SARGrievance(TimeStampedModel):
    sar = models.ForeignKey(SAR, on_delete=models.CASCADE, related_name="grievances")
    filed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    complaint = models.TextField()
    outcome = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
