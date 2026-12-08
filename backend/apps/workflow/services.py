"""Routing engine: resolve assignees, advance stages, log actions."""
import hashlib

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone

from apps.core.tenancy import get_current_tenant
from apps.org.models import AuthorityAssignment, Delegation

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


def resolve_assignees(stage, instance):
    """All resolvable assignees for a stage (parallel stages get them all)."""
    employee = instance.subject.employee if hasattr(instance.subject, "employee") else instance.subject
    if stage.assignee_strategy == "FIXED_USER":
        return [stage.fixed_user] if stage.fixed_user else []
    if stage.assignee_strategy == "ROLE":
        qs = User.objects.filter(roles__role=stage.role).distinct()
        return list(qs) if stage.is_parallel else list(qs[:1])
    if stage.assignee_strategy == "AUTHORITY_OF_ORG":
        unit = employee.org_unit
        while unit is not None:
            holders = AuthorityAssignment.objects.filter(
                post__kind=stage.post_kind, post__org_unit=unit,
                end_date__isnull=True,
            ).select_related("user")
            users = [a.user for a in holders]
            if users:
                return users if stage.is_parallel else users[:1]
            unit = unit.parent
        return []
    if stage.assignee_strategy == "AUTHORITY_OF_FACULTY":
        holders = AuthorityAssignment.objects.filter(
            post__kind=stage.post_kind, post__org_unit__faculty=employee.faculty,
            end_date__isnull=True,
        ).select_related("user")
        users = [a.user for a in holders]
        return users if stage.is_parallel else users[:1]
    return []


def resolve_assignee(stage, instance):
    users = resolve_assignees(stage, instance)
    return users[0] if users else None


def _active_delegation(user):
    """Delegation in force today for `user` (task lands on delegate instead)."""
    if not user:
        return None
    today = timezone.now().date()
    return Delegation.objects.filter(
        from_user=user, is_active=True, from_date__lte=today, to_date__gte=today
    ).select_related("to_user").first()


def delegating_to(user):
    """Users whose tasks `user` may currently see/act on as an active delegate."""
    today = timezone.now().date()
    return set(
        Delegation.objects.filter(
            to_user=user, is_active=True, from_date__lte=today, to_date__gte=today
        ).values_list("from_user_id", flat=True)
    )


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


def _subject_link(instance):
    doc = instance.definition.doc_type
    return f"/sar?id={instance.subject_id}" if doc == "SAR" else ""


def _subject_owner(instance):
    emp = getattr(instance.subject, "employee", None)
    return getattr(emp, "user", None) if emp else None


def _resolve_delegate(user):
    """Follow the delegation chain (A→B→C lands on C). A delegation cycle
    keeps the original assignee rather than looping forever."""
    seen = {user.pk}
    current = user
    for _ in range(5):
        deleg = _active_delegation(current)
        if not deleg:
            break
        if deleg.to_user_id in seen:
            return user, None  # loop — stay with the original holder
        seen.add(deleg.to_user_id)
        current = deleg.to_user
    if current.pk == user.pk:
        return user, None
    return current, user


def _open_task(instance, stage):
    """Open the stage's task(s). Parallel stages open one per assignee —
    the stage completes only when every pending task has been acted on."""
    due = None
    if stage.sla_days:
        due = timezone.now().date() + timezone.timedelta(days=stage.sla_days)
    assignees = (
        resolve_assignees(stage, instance)
        if stage.is_parallel else [resolve_assignee(stage, instance)]
    )
    # the subject can never hold a verification task on their own file
    owner = _subject_owner(instance)
    owner_id = getattr(owner, "pk", None)
    assignees = [u for u in assignees if u and u.pk != owner_id]
    if not assignees:
        # vacant post (or the only resolvable holder is the subject) — park on
        # the admin desk and alert, never silently stall the file
        from apps.notifications.services import notify
        tenant = (
            get_current_tenant()
            or getattr(instance, "tenant", None)
            or getattr(instance.definition, "tenant", None)
            or getattr(instance.subject, "tenant", None)
        )
        admin_desk = User.objects.filter(
            roles__role__in=("ADMIN", "REGISTRAR"), is_active=True)
        if tenant is not None:
            admin_desk = admin_desk.filter(tenant=tenant, roles__tenant=tenant)
        else:
            admin_desk = admin_desk.filter(tenant__isnull=True, roles__tenant__isnull=True)
        fallback = admin_desk.order_by("pk").first()
        if fallback:
            assignees = [fallback]
            for admin in admin_desk.distinct():
                notify(
                    admin, "ROUTING_GAP",
                    f"Routing gap — {stage.label}",
                    f"{instance.subject}: no active post-holder resolved; "
                    f"task parked on the admin desk.",
                    link=_subject_link(instance),
                )
        else:
            assignees = [None]
    tasks = []
    for user in assignees:
        assignee, on_behalf = _resolve_delegate(user) if user else (None, None)
        tasks.append(WorkflowTask.objects.create(
            instance=instance, stage=stage,
            assignee=assignee, on_behalf_of=on_behalf, due_at=due,
        ))
    _sync_subject_status(instance, stage)
    from apps.notifications.services import notify
    for task in tasks:
        if task.assignee:
            notify(
                task.assignee, "TASK_OPENED",
                f"{instance.definition.doc_type} — {stage.label}",
                f"{instance.subject} is on your desk.",
                link=_subject_link(instance),
            )
    return tasks[0]


def act(task, actor, action, comment="", payload=None, ip=None):
    if task.status != TaskStatus.PENDING:
        raise ValueError("Task already acted on.")
    # cycle deadline gate (SAR subjects only)
    sar = task.instance.subject
    if task.instance.definition.doc_type == "SAR" and sar is not None:
        dl = sar.cycle.deadlines.filter(stage_key=task.stage.key).first()
        if dl and timezone.now().date() > dl.due_date and not dl.allow_late:
            raise ValueError(f"Deadline passed for {task.stage.label} ({dl.due_date}).")
    if action not in task.stage.allowed_actions:
        raise ValueError(f"{action} not allowed at stage {task.stage.key}.")
    if action in (StageAction.RETURN, StageAction.REJECT) and not comment:
        raise ValueError(f"{action.lower()} requires a reason.")

    stamp = hashlib.sha256(
        f"{task.pk}|{actor.pk}|{action}|{timezone.now().isoformat()}".encode()
    ).hexdigest()
    WorkflowAction.objects.create(
        task=task, actor=actor, action=action, comment=comment,
        payload=payload or {}, ip_address=ip, signature_hash=stamp,
    )
    task.status = TaskStatus.ACTED
    task.acted_at = timezone.now()
    if actor != task.assignee and task.on_behalf_of_id is None:
        task.on_behalf_of = task.assignee  # delegate acting for the holder
    task.save(update_fields=["status", "acted_at", "on_behalf_of"])

    instance = task.instance
    stage = task.stage

    from apps.audit.services import log
    from apps.notifications.services import notify
    owner = _subject_owner(instance)
    log(actor, f"WORKFLOW_{action}", instance.definition.doc_type, instance.subject_id,
        before={"stage": stage.key},
        after={"action": action, "comment": comment[:200],
               "on_behalf_of": str(task.on_behalf_of) if task.on_behalf_of else None},
        ip=ip)

    # parallel stage: pending siblings gate the advance; a return/reject
    # cancels them outright
    if stage.is_parallel:
        siblings = instance.tasks.filter(
            stage=stage, status=TaskStatus.PENDING).exclude(pk=task.pk)
        if action in (StageAction.RETURN, StageAction.REJECT):
            siblings.update(status=TaskStatus.CANCELLED)
        elif siblings.exists():
            return instance  # others must still act — stage stays open

    if action == StageAction.RETURN:
        # RETURN = back to the owner for corrections; resubmission starts a
        # fresh instance and cancels any stale pending tasks (see sar.views)
        instance.status = InstanceStatus.RETURNED
        instance.save(update_fields=["status"])
        _sync_subject_status(instance, terminal="RETURNED")
        if owner:
            notify(owner, "RETURNED", f"{instance.definition.doc_type} returned",
                   f"{stage.label}: {comment}", link=_subject_link(instance))
        return instance
    if action in (StageAction.REJECT,):
        instance.status = InstanceStatus.REJECTED
        instance.save(update_fields=["status"])
        _sync_subject_status(instance, terminal="DISQUALIFIED")
        subject = instance.subject
        if subject is not None and hasattr(subject, "disqualified"):
            subject.disqualified = True
            subject.disqualification_reason = comment
            subject.save(update_fields=["disqualified", "disqualification_reason"])
        if owner:
            notify(owner, "REJECTED", f"{instance.definition.doc_type} rejected",
                   comment, link=_subject_link(instance))
        return instance
    nxt = stage.definition.stages.filter(order__gt=stage.order).order_by("order").first()
    if nxt is None or stage.is_final:
        instance.status = InstanceStatus.COMPLETED
        instance.save(update_fields=["status"])
        _sync_subject_status(instance, terminal="LOCKED")
        if owner:
            notify(owner, "COMPLETED", f"{instance.definition.doc_type} finalized",
                   f"Your {instance.definition.doc_type} cleared all stages.",
                   link=_subject_link(instance))
    else:
        _open_task(instance, nxt)
        if owner and action in (StageAction.VERIFY, StageAction.APPROVE, StageAction.SCORE):
            notify(owner, "PROGRESS", f"{instance.definition.doc_type} moved forward",
                   f"{stage.label} {action.lower()}ed — now at {nxt.label}.",
                   link=_subject_link(instance))
    return instance


def escalate_overdue(now=None):
    """SLA breach sweep — notify assignee once per overdue task, then the
    escalation target (next stage's resolvable authority; ADMIN if none)."""
    from apps.notifications.services import notify

    now = now or timezone.now()
    today = now.date()
    escalated = 0
    overdue = WorkflowTask.objects.select_related(
        "instance__definition", "stage", "assignee"
    ).filter(status=TaskStatus.PENDING, due_at__lt=today)
    for task in overdue:
        first_breach = task.escalated_at is None
        if task.assignee and first_breach:
            notify(
                task.assignee, "SLA_BREACH",
                f"Overdue — {task.stage.label}",
                f"{task.instance.subject} is past its {task.due_at} deadline.",
                link=_subject_link(task.instance),
            )
        if first_breach:
            nxt = task.stage.definition.stages.filter(
                order__gt=task.stage.order).order_by("order").first()
            target = resolve_assignee(nxt, task.instance) if nxt else None
            if target is None:
                target = User.objects.filter(roles__role="ADMIN").first()
            if target and target != task.assignee:
                notify(
                    target, "SLA_BREACH",
                    f"Escalation — {task.stage.label} overdue",
                    f"{task.instance.subject} still pending past {task.due_at} "
                    f"(assignee: {task.assignee or 'unresolved'}).",
                    link=_subject_link(task.instance),
                )
        task.escalated_at = now
        task.save(update_fields=["escalated_at"])
        escalated += 1
    return escalated
