"""Routing engine: resolve assignees, advance stages, log actions."""
import hashlib

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from apps.accounts.models import Role
from apps.org.models import AuthorityAssignment, PostKind

from .models import (
    InstanceStatus, RoutingRule, StageAction, TaskStatus,
    WorkflowAction, WorkflowDefinition, WorkflowInstance, WorkflowTask,
)

User = get_user_model()


def pick_definition(employee, doc_type="SAR"):
    """Routing matrix: first matching rule by priority; default = doc_type's active def."""
    rules = RoutingRule.objects.filter(
        doc_type=doc_type
    ).select_related("definition").order_by("priority")
    for r in rules:
        if r.faculty_id and r.faculty_id != employee.faculty_id:
            continue
        if r.designation and r.designation != employee.designation:
            continue
        if r.appointment_type and r.appointment_type != employee.appointment_type:
            continue
        if r.has_post_kind:
            holds = AuthorityAssignment.objects.filter(
                user=employee.user, post__kind=r.has_post_kind, end_date__isnull=True
            ).exists()
            if not holds:
                continue
        return r.definition
    return WorkflowDefinition.objects.filter(doc_type=doc_type, is_active=True).first()


def resolve_assignee(stage, instance):
    employee = instance.subject.employee if hasattr(instance.subject, "employee") else instance.subject
    if stage.assignee_strategy == "FIXED_USER":
        return stage.fixed_user
    if stage.assignee_strategy == "ROLE":
        ur = User.objects.filter(roles__role=stage.role).first()
        return ur
    if stage.assignee_strategy == "AUTHORITY_OF_ORG":
        a = AuthorityAssignment.objects.filter(
            post__kind=stage.post_kind, post__org_unit=employee.org_unit,
            end_date__isnull=True,
        ).select_related("user").first()
        return a.user if a else None
    if stage.assignee_strategy == "AUTHORITY_OF_FACULTY":
        a = AuthorityAssignment.objects.filter(
            post__kind=stage.post_kind, post__org_unit__faculty=employee.faculty,
            end_date__isnull=True,
        ).select_related("user").first()
        return a.user if a else None
    return None


def start_workflow(subject, submitted_by, doc_type="SAR"):
    employee = subject.employee if hasattr(subject, "employee") else subject
    definition = pick_definition(employee, doc_type)
    if not definition:
        raise ValueError(f"No workflow definition for {doc_type}")
    instance = WorkflowInstance.objects.create(
        definition=definition,
        subject_type=ContentType.objects.get_for_model(subject),
        subject_id=str(subject.pk),
        submitted_by=submitted_by,
    )
    first = definition.stages.order_by("order").first()
    _open_task(instance, first)
    return instance


def _sync_subject_status(instance, stage=None, terminal=None):
    """Mirror workflow position onto the subject's own status field (e.g. SAR.status)."""
    subject = instance.subject
    if subject is None or not hasattr(subject, "status"):
        return
    if terminal:
        subject.status = terminal
    elif stage and stage.status_hint:
        subject.status = stage.status_hint
    else:
        return
    subject.save(update_fields=["status"])


def _open_task(instance, stage):
    due = None
    if stage.sla_days:
        due = timezone.now().date() + timezone.timedelta(days=stage.sla_days)
    task = WorkflowTask.objects.create(
        instance=instance, stage=stage,
        assignee=resolve_assignee(stage, instance), due_at=due,
    )
    _sync_subject_status(instance, stage)
    return task


def act(task, actor, action, comment="", payload=None, ip=None):
    if task.status != TaskStatus.PENDING:
        raise ValueError("Task already acted on.")
    if action not in task.stage.allowed_actions:
        raise ValueError(f"{action} not allowed at stage {task.stage.key}.")
    if action == StageAction.RETURN and not comment:
        raise ValueError("Return requires a reason.")

    stamp = hashlib.sha256(
        f"{task.pk}|{actor.pk}|{action}|{timezone.now().isoformat()}".encode()
    ).hexdigest()
    WorkflowAction.objects.create(
        task=task, actor=actor, action=action, comment=comment,
        payload=payload or {}, ip_address=ip, signature_hash=stamp,
    )
    task.status = TaskStatus.ACTED
    task.acted_at = timezone.now()
    task.save(update_fields=["status", "acted_at"])

    instance = task.instance
    stage = task.stage
    if action == StageAction.RETURN:
        prev = (
            instance.tasks.filter(stage__order__lt=stage.order)
            .order_by("-stage__order").first()
        )
        instance.status = InstanceStatus.RETURNED
        instance.save(update_fields=["status"])
        _sync_subject_status(instance, terminal="RETURNED")
        if prev:
            _open_task(instance, prev.stage)
        return instance
    if action in (StageAction.REJECT,):
        instance.status = InstanceStatus.REJECTED
        instance.save(update_fields=["status"])
        _sync_subject_status(instance, terminal="DISQUALIFIED")
        return instance
    nxt = stage.definition.stages.filter(order__gt=stage.order).order_by("order").first()
    if nxt is None or stage.is_final:
        instance.status = InstanceStatus.COMPLETED
        instance.save(update_fields=["status"])
        _sync_subject_status(instance, terminal="LOCKED")
    else:
        _open_task(instance, nxt)
    return instance
