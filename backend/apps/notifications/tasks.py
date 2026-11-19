from celery import shared_task
from django.core.mail import send_mail

from .models import EmailTemplate, Notification


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_notification_email(self, notification_id):
    """Deliver a notification by email (EmailTemplate render when keyed)."""
    try:
        n = Notification.objects.select_related("user").get(pk=notification_id)
    except Notification.DoesNotExist:
        return
    user = n.user
    if not user.email:
        return
    subject, body = n.title, n.body
    tpl = EmailTemplate.objects.filter(key=n.kind).first()
    if tpl:
        subject = tpl.subject.format(
            user=user, title=n.title, body=n.body, link=n.link)
        body = tpl.body.format(user=user, title=n.title, body=n.body, link=n.link)
    text = f"{body}\n\n{n.link}".strip() if n.link else body
    try:
        send_mail(subject, text, None, [user.email], fail_silently=False)
    except Exception as exc:
        raise self.retry(exc=exc)
