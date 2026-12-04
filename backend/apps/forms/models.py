from django.db import models

from apps.core.models import TimeStampedModel, TenantModel


class DataSourceKind(models.TextChoices):
    PROFILE = "PROFILE", "Profile field"
    ACTIVITY = "ACTIVITY", "Activity record set"
    COMPUTED = "COMPUTED", "Computed expression"
    MANUAL = "MANUAL", "Manual entry"
    AUTHORITY = "AUTHORITY", "Authority-written"


class FieldType(models.TextChoices):
    NUMBER = "NUMBER", "Number"
    COUNT_WEIGHT = "COUNT_WEIGHT", "Count × weight"
    MONEY_MILLION = "MONEY_MILLION", "Amount (million Rs)"
    SELECT = "SELECT", "Select"
    TEXT = "TEXT", "Text"
    DATE = "DATE", "Date"
    ROWS = "ROWS", "Row set (records)"
    FILE = "FILE", "Evidence file"


class FormTemplate(TenantModel):
    doc_type = models.CharField(max_length=60)
    name = models.CharField(max_length=160)
    version = models.PositiveIntegerField(default=1)
    applies_to = models.JSONField(default=dict, blank=True)  # faculty/designation/type filters
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("tenant", "doc_type", "version")

    def __str__(self):
        return f"{self.name} v{self.version}"


class FormSection(TenantModel):
    template = models.ForeignKey(FormTemplate, on_delete=models.CASCADE, related_name="sections")
    key = models.SlugField(max_length=40)
    title = models.CharField(max_length=160)
    order = models.PositiveIntegerField()
    max_marks = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    help_text = models.TextField(blank=True)  # proforma narration — what this category is
    rule = models.JSONField(default=dict, blank=True)  # e.g. Math&Stat alt_max variant

    class Meta:
        ordering = ("order",)


class FormParameter(TenantModel):
    section = models.ForeignKey(FormSection, on_delete=models.CASCADE, related_name="parameters")
    key = models.SlugField(max_length=60)
    label = models.CharField(max_length=300)
    field_type = models.CharField(max_length=20, choices=FieldType.choices)
    order = models.PositiveIntegerField(default=0)
    data_source = models.CharField(
        max_length=12, choices=DataSourceKind.choices, default=DataSourceKind.MANUAL
    )
    source_spec = models.JSONField(default=dict, blank=True)  # {"path": "employee.cnic"} etc.
    weight = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    cap = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    options = models.JSONField(default=list, blank=True)
    rule = models.JSONField(default=dict, blank=True)  # visibility/eligibility expr (JSON-logic)
    requires_evidence = models.BooleanField(default=False)
    verifier_role = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ("order",)
