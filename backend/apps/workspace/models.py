from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel, TenantModel


class EventKind(models.TextChoices):
    MEETING = "MEETING", "Meeting"
    CLASS = "CLASS", "Class / Lecture"
    DEADLINE = "DEADLINE", "Deadline"
    EVENT = "EVENT", "University Event"
    LEAVE = "LEAVE", "Leave / Holiday"
    OTHER = "OTHER", "Other"


class EventScope(models.TextChoices):
    PERSONAL = "PERSONAL", "Personal"
    DEPARTMENT = "DEPARTMENT", "Department"
    FACULTY = "FACULTY", "Faculty"
    UNIVERSITY = "UNIVERSITY", "University-wide"


class CalendarEvent(TenantModel):
    """Workspace calendar item — personal or org-scoped, with meeting invitees."""

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="calendar_events"
    )
    kind = models.CharField(max_length=12, choices=EventKind.choices, default=EventKind.EVENT)
    scope = models.CharField(
        max_length=12, choices=EventScope.choices, default=EventScope.PERSONAL
    )
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200, blank=True)
    start = models.DateTimeField()
    end = models.DateTimeField(null=True, blank=True)
    all_day = models.BooleanField(default=False)
    org_unit = models.ForeignKey(
        "org.OrgUnit", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="calendar_events",
    )
    faculty = models.ForeignKey(
        "org.Faculty", null=True, blank=True, on_delete=models.SET_NULL,
        related_name="calendar_events",
    )
    attendees = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name="invited_events"
    )

    class Meta:
        ordering = ["start"]

    def __str__(self):
        return f"{self.title} @ {self.start:%Y-%m-%d %H:%M}"
