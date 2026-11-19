from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models

from apps.core.models import TimeStampedModel


class AssigneeStrategy(models.TextChoices):
    AUTHORITY_OF_ORG = "AUTHORITY_OF_ORG", "Holder of post in subject's org unit"
    AUTHORITY_OF_FACULTY = "AUTHORITY_OF_FACULTY", "Holder of post in subject's faculty"
    ROLE = "ROLE", "Any user with role"
    FIXED_USER = "FIXED_USER", "Fixed user"
    SUPERIOR_OF_PREVIOUS = "SUPERIOR_OF_PREVIOUS", "Superior of previous actor"


class WorkflowDefinition(TimeStampedModel):
    name = models.CharField(max_length=120)
    doc_type = models.CharField(max_length=60)  # e.g. "SAR", "LEAVE", "GENERIC"
    version = models.PositiveIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ("doc_type", "version")

    def __str__(self):
        return f"{self.name} v{self.version}"


class StageAction(models.TextChoices):
    APPROVE = "APPROVE", "Approve"
    VERIFY = "VERIFY", "Verify"
    SCORE = "SCORE", "Score / award marks"
    COMMENT = "COMMENT", "Comment"
    RETURN = "RETURN", "Return with reason"
    FORWARD = "FORWARD", "Forward"
    REJECT = "REJECT", "Reject"


class WorkflowStage(TimeStampedModel):
    definition = models.ForeignKey(
        WorkflowDefinition, on_delete=models.CASCADE, related_name="stages"
    )
    key = models.SlugField(max_length=40)
    label = models.CharField(max_length=120)
    order = models.PositiveIntegerField()
    assignee_strategy = models.CharField(max_length=30, choices=AssigneeStrategy.choices)
    post_kind = models.CharField(max_length=20, blank=True)   # for AUTHORITY_OF_*
    role = models.CharField(max_length=20, blank=True)        # for ROLE
    fixed_user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL
    )
    allowed_actions = models.JSONField(default=list)  # e.g. ["APPROVE","RETURN","SCORE"]
    required_payload = models.JSONField(default=dict, blank=True)
    sla_days = models.PositiveIntegerField(null=True, blank=True)
    status_hint = models.CharField(
        max_length=20, blank=True,
        help_text="While this stage is open, the subject's status field shows this value (e.g. HOD_REVIEW).",
    )
    is_parallel = models.BooleanField(default=False)
    is_final = models.BooleanField(default=False)

    class Meta:
        ordering = ("order",)
        unique_together = ("definition", "order")

    def __str__(self):
        return f"{self.definition.name} · {self.order}. {self.label}"


class RoutingRule(TimeStampedModel):
    """Pick a workflow by subject attributes — config rows, not code."""
    doc_type = models.CharField(max_length=60)
    definition = models.ForeignKey(WorkflowDefinition, on_delete=models.PROTECT)
    faculty = models.ForeignKey("org.Faculty", null=True, blank=True, on_delete=models.CASCADE)
    designation = models.CharField(max_length=20, blank=True)
    appointment_type = models.CharField(max_length=20, blank=True)
    has_post_kind = models.CharField(max_length=20, blank=True)  # subject holds e.g. HOD
    priority = models.PositiveIntegerField(default=100)

    class Meta:
        ordering = ("priority",)


class InstanceStatus(models.TextChoices):
    RUNNING = "RUNNING", "Running"
    RETURNED = "RETURNED", "Returned to a previous stage"
    COMPLETED = "COMPLETED", "Completed"
    REJECTED = "REJECTED", "Rejected"
    CANCELLED = "CANCELLED", "Cancelled"


class WorkflowInstance(TimeStampedModel):
    definition = models.ForeignKey(WorkflowDefinition, on_delete=models.PROTECT)
    subject_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    subject_id = models.CharField(max_length=64)
    subject = GenericForeignKey("subject_type", "subject_id")
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL
    )
    status = models.CharField(
        max_length=12, choices=InstanceStatus.choices, default=InstanceStatus.RUNNING
    )

    def __str__(self):
        return f"{self.definition.doc_type}#{self.pk} {self.status}"


class TaskStatus(models.TextChoices):
    PENDING = "PENDING", "Pending"
    ACTED = "ACTED", "Acted"
    SKIPPED = "SKIPPED", "Skipped"
    CANCELLED = "CANCELLED", "Cancelled"


class WorkflowTask(TimeStampedModel):
    instance = models.ForeignKey(
        WorkflowInstance, on_delete=models.CASCADE, related_name="tasks"
    )
    stage = models.ForeignKey(WorkflowStage, on_delete=models.PROTECT)
    assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="tasks"
    )
    on_behalf_of = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True,
        on_delete=models.SET_NULL, related_name="delegated_tasks",
    )
    status = models.CharField(
        max_length=10, choices=TaskStatus.choices, default=TaskStatus.PENDING
    )
    due_at = models.DateField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    acted_at = models.DateTimeField(null=True, blank=True)
    escalated_at = models.DateTimeField(null=True, blank=True)


class WorkflowAction(TimeStampedModel):
    """Append-only action record — the audit trail of the chain."""
    task = models.ForeignKey(WorkflowTask, on_delete=models.CASCADE, related_name="actions")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=10, choices=StageAction.choices)
    comment = models.TextField(blank=True)
    payload = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    signature_hash = models.CharField(max_length=64, blank=True)  # e-sign stamp
