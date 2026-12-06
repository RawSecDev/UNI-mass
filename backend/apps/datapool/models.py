from django.db import models

from apps.core.models import TenantModel


class Dataset(TenantModel):
    """Named, tenant-aware logical dataset consumed by metrics and reports."""
    class Trust(models.TextChoices):
        VERIFIED_ONLY = "VERIFIED_ONLY", "Verified only"
        INCLUDE_CLAIMED = "INCLUDE_CLAIMED", "Include claimed, labelled"
        ALL = "ALL", "All rows"

    class Grain(models.TextChoices):
        RECORD = "record", "Record"
        EMPLOYEE = "employee", "Employee"
        ORG_UNIT = "org_unit", "Org unit"
        PROGRAM = "program", "Program"

    code = models.SlugField(max_length=80)
    label = models.CharField(max_length=160)
    base_model = models.CharField(max_length=120)  # e.g. oric.Publication
    default_filters = models.JSONField(default=dict, blank=True)
    trust = models.CharField(max_length=20, choices=Trust.choices, default=Trust.VERIFIED_ONLY)
    grain = models.CharField(max_length=20, choices=Grain.choices, default=Grain.RECORD)
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "code"], name="uniq_dataset_code")]

    def __str__(self):
        return self.code


class Metric(TenantModel):
    class Aggregation(models.TextChoices):
        COUNT = "COUNT", "Count"
        SUM = "SUM", "Sum"
        AVG = "AVG", "Average"
        MAX = "MAX", "Maximum"
        DISTINCT = "DISTINCT", "Distinct count"

    code = models.SlugField(max_length=80)
    label = models.CharField(max_length=160)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="metrics")
    aggregation = models.CharField(max_length=10, choices=Aggregation.choices, default=Aggregation.COUNT)
    field = models.CharField(max_length=100, blank=True)
    filters = models.JSONField(default=dict, blank=True)
    unit = models.CharField(max_length=40, blank=True)
    period_semantics = models.CharField(max_length=20, default="overlap")  # overlap/start_in/end_in

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "code"], name="uniq_metric_code")]

    def __str__(self):
        return self.code


class ReportTemplate(TenantModel):
    code = models.SlugField(max_length=100)
    version = models.PositiveIntegerField(default=1)
    label = models.CharField(max_length=200)
    regulator = models.CharField(max_length=80, blank=True)
    period_kind = models.CharField(max_length=20, default="CALENDAR_YEAR")
    output_kinds = models.JSONField(default=list, blank=True)
    owner_roles = models.JSONField(default=list, blank=True)
    effective_from = models.DateField(null=True, blank=True)
    effective_to = models.DateField(null=True, blank=True)
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "code", "version"], name="uniq_report_template_version")]

    def __str__(self):
        return f"{self.code} v{self.version}"


class ReportSection(TenantModel):
    template = models.ForeignKey(ReportTemplate, on_delete=models.CASCADE, related_name="sections")
    key = models.SlugField(max_length=80)
    heading = models.CharField(max_length=200)
    dataset = models.ForeignKey(Dataset, null=True, blank=True, on_delete=models.SET_NULL, related_name="report_sections")
    grain = models.CharField(max_length=20, default="record")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("order", "id")
        constraints = [models.UniqueConstraint(fields=["template", "key"], name="uniq_report_section_key")]


class ReportColumn(TenantModel):
    class SourceKind(models.TextChoices):
        FIELD = "field", "Model field"
        METRIC = "metric", "Metric"
        VOCAB = "vocab", "Vocabulary mapping"
        CONST = "const", "Constant"
        EXPR = "expr", "Expression"

    section = models.ForeignKey(ReportSection, on_delete=models.CASCADE, related_name="columns")
    key = models.SlugField(max_length=80)
    header = models.CharField(max_length=200)
    source_kind = models.CharField(max_length=10, choices=SourceKind.choices)
    source = models.CharField(max_length=240)
    required = models.BooleanField(default=False)
    validation = models.JSONField(default=dict, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("order", "id")
        constraints = [models.UniqueConstraint(fields=["section", "key"], name="uniq_report_column_key")]


class ReportRun(TenantModel):
    """Auditable, reproducible asynchronous execution of a ReportTemplate."""
    class Status(models.TextChoices):
        QUEUED = "QUEUED", "Queued"
        RUNNING = "RUNNING", "Running"
        DONE = "DONE", "Done"
        FAILED = "FAILED", "Failed"

    template = models.ForeignKey(ReportTemplate, on_delete=models.PROTECT, related_name="runs")
    period = models.ForeignKey("core.ReportingPeriod", null=True, blank=True, on_delete=models.SET_NULL, related_name="report_runs")
    requested_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL, related_name="report_runs")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUED)
    params = models.JSONField(default=dict, blank=True)
    row_counts = models.JSONField(default=dict, blank=True)
    data_snapshot = models.JSONField(default=dict, blank=True)
    artifact = models.FileField(upload_to="report-runs/", null=True, blank=True)
    artifact_sha256 = models.CharField(max_length=64, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    error = models.TextField(blank=True)


class QualityRule(TenantModel):
    """Config-driven data-quality rule evaluated against a Dataset."""
    class Severity(models.TextChoices):
        BLOCKER = "BLOCKER", "Blocker"
        WARN = "WARN", "Warning"

    code = models.SlugField(max_length=80)
    label = models.CharField(max_length=180)
    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name="quality_rules")
    severity = models.CharField(max_length=10, choices=Severity.choices, default=Severity.WARN)
    check_spec = models.JSONField(default=dict)
    message = models.CharField(max_length=300)
    templates = models.JSONField(default=list, blank=True)  # report-template codes this blocks/warns
    active = models.BooleanField(default=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "code"], name="uniq_quality_rule_code")]


class QualityIssue(TenantModel):
    """Materialized quality finding; recomputation resolves stale rows."""
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        RESOLVED = "RESOLVED", "Resolved"
        WAIVED = "WAIVED", "Waived"

    rule = models.ForeignKey(QualityRule, on_delete=models.CASCADE, related_name="issues")
    record_model = models.CharField(max_length=120)
    record_id = models.CharField(max_length=64)
    fingerprint = models.CharField(max_length=64)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    details = models.JSONField(default=dict, blank=True)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["tenant", "fingerprint"], name="uniq_quality_issue_fingerprint")]


class ImportBatch(TenantModel):
    """Auditable CSV capture batch. Rows are validated before commit and created
    ids are retained so a bad batch can be reversed operationally."""
    class Status(models.TextChoices):
        UPLOADED = "UPLOADED", "Uploaded"
        VALIDATED = "VALIDATED", "Validated"
        COMMITTED = "COMMITTED", "Committed"
        FAILED = "FAILED", "Failed"

    dataset = models.ForeignKey(Dataset, on_delete=models.PROTECT, related_name="import_batches")
    file = models.FileField(upload_to="import-batches/")
    uploaded_by = models.ForeignKey("accounts.User", null=True, blank=True, on_delete=models.SET_NULL)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.UPLOADED)
    rows_total = models.PositiveIntegerField(default=0)
    rows_valid = models.PositiveIntegerField(default=0)
    errors = models.JSONField(default=list, blank=True)
    committed_count = models.PositiveIntegerField(default=0)
    created_ids = models.JSONField(default=list, blank=True)
    committed_at = models.DateTimeField(null=True, blank=True)
