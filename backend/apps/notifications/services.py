from .models import Notification


def notify(user, kind, title, body="", link=""):
    """In-app notification + optional email. Respects preferences;
    email goes through Celery when a broker is up, else direct SMTP."""
    if not user or not getattr(user, "is_authenticated", False):
        return None
    pref = getattr(user, "notification_pref", None)
    if pref and not pref.in_app:
        return None
    n = Notification.objects.create(
        user=user, kind=kind, title=title, body=body, link=link
    )
    wants_email = pref.email if pref else True  # default: on
    if wants_email and user.email:
        from .tasks import send_notification_email
        try:
            send_notification_email.delay(str(n.id))
        except Exception:
            # no broker — run the same task body inline so EmailTemplate
            # rendering still applies
            send_notification_email(str(n.id))
    return n
