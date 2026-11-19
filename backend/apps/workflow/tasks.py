from celery import shared_task


@shared_task
def escalate_overdue_task():
    """Beat entry point: sweep overdue workflow tasks, notify + escalate."""
    from .services import escalate_overdue
    return escalate_overdue()
