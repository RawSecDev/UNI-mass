from .models import Notification


def notify(user, kind, title, body="", link=""):
    """In-app notification. Respects user preference; no-op for anonymous."""
    if not user or not getattr(user, "is_authenticated", False):
        return None
    pref = getattr(user, "notification_pref", None)
    if pref and not pref.in_app:
        return None
    return Notification.objects.create(
        user=user, kind=kind, title=title, body=body, link=link
    )
