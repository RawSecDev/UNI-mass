from django.db.models import F, Q
from django.utils import timezone
from rest_framework import permissions, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import AttendanceRecord
from apps.accounts.permissions import is_tenant_admin
from apps.oric.models import Project, Publication, ResearchGrant
from apps.people.models import Employee
from apps.sar.models import SAR, EvaluationCycle
from apps.workflow.models import WorkflowTask

from .models import CalendarEvent, EventScope
from .serializers import CalendarEventSerializer


def _employee(user):
    return Employee.objects.filter(user=user).select_related("org_unit", "faculty").first()


def scoped_events(user):
    """Events this user may see: own, invited, or matching their org scope."""
    qs = CalendarEvent.objects.all()
    visible = Q(owner=user) | Q(attendees=user) | Q(scope=EventScope.UNIVERSITY)
    emp = _employee(user)
    if emp:
        if emp.org_unit_id:
            visible |= Q(scope=EventScope.DEPARTMENT, org_unit=emp.org_unit)
        if emp.faculty_id:
            visible |= Q(scope=EventScope.FACULTY, faculty=emp.faculty)
    if is_tenant_admin(user):
        return qs
    return qs.filter(visible).distinct()


class CalendarEventViewSet(viewsets.ModelViewSet):
    serializer_class = CalendarEventSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        qs = scoped_events(self.request.user)
        frm = self.request.query_params.get("from")
        to = self.request.query_params.get("to")
        if frm:
            qs = qs.filter(start__date__gte=frm)
        if to:
            qs = qs.filter(start__date__lte=to)
        return qs

    def perform_destroy(self, instance):
        if instance.owner_id != self.request.user.id and not is_tenant_admin(self.request.user):
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("Only the owner can delete this event.")
        instance.delete()


class AgendaView(APIView):
    """Unified day feed — events + desk tasks + SAR deadlines + presence marks."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        frm = request.query_params.get("from") or str(timezone.localdate())
        to = request.query_params.get("to") or frm
        items = []

        for ev in scoped_events(request.user).filter(
                start__date__gte=frm, start__date__lte=to):
            items.append({
                "date": str(ev.start.date()), "kind": ev.kind, "title": ev.title,
                "sub": ev.location or ev.get_scope_display(),
                "time": None if ev.all_day else ev.start.strftime("%H:%M"),
                "ref": f"event:{ev.id}", "scope": ev.scope,
            })

        for t in WorkflowTask.objects.filter(
                assignee=request.user, status="PENDING",
                due_at__gte=frm, due_at__lte=to).select_related("stage", "instance"):
            items.append({
                "date": str(t.due_at), "kind": "TASK",
                "title": f"Desk task due — {t.instance.subject}",
                "sub": str(t.stage), "time": None, "ref": f"task:{t.id}", "scope": "WORK",
            })

        for c in EvaluationCycle.objects.filter(status="OPEN").prefetch_related("deadlines"):
            for d in c.deadlines.filter(due_date__gte=frm, due_date__lte=to):
                items.append({
                    "date": str(d.due_date), "kind": "SAR_DEADLINE",
                    "title": f"{d.label}", "sub": f"SAR cycle {c.name}",
                    "time": None, "ref": f"cycle:{c.id}", "scope": "SAR",
                })

        for a in AttendanceRecord.objects.filter(
                user=request.user, date__gte=frm, date__lte=to):
            items.append({
                "date": str(a.date), "kind": "PRESENCE",
                "title": "Present", "sub": a.check_in.strftime("%H:%M"),
                "time": a.check_in.strftime("%H:%M"), "ref": f"att:{a.id}", "scope": "SELF",
            })

        return Response({"from": frm, "to": to, "items": items})


class EfficiencyView(APIView):
    """Computed efficiency report — presence, desk SLA, SAR history, ORIC output."""

    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        user = request.user
        emp = _employee(user)

        presence = AttendanceRecord.objects.filter(user=user)
        tasks = WorkflowTask.objects.filter(assignee=user)
        acted = tasks.filter(status="ACTED")
        on_time = acted.filter(acted_at__date__lte=F("due_at")).count()

        sars = []
        if emp:
            for s in SAR.objects.filter(employee=emp).select_related("cycle"):
                sars.append({
                    "cycle": s.cycle.name, "status": s.status,
                    "claimed": str(s.total_claimed or ""), "verified": str(s.total_verified or ""),
                    "grade": s.grade_label, "version": s.version,
                })
            oric = {
                "publications": Publication.objects.filter(employee=emp, status="VERIFIED").count(),
                "grants": ResearchGrant.objects.filter(employee=emp, status="VERIFIED").count(),
                "projects": Project.objects.filter(employee=emp, status="VERIFIED").count(),
            }
        else:
            oric = {"publications": 0, "grants": 0, "projects": 0}

        return Response({
            "employee": emp.full_name if emp else str(user),
            "presence_days": presence.count(),
            "last_presence": str(presence.first().date) if presence.exists() else None,
            "tasks": {
                "total": tasks.count(), "pending": tasks.filter(status="PENDING").count(),
                "acted": acted.count(), "on_time": on_time,
            },
            "sars": sars,
            "oric": oric,
        })
