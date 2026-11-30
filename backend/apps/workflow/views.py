from django.conf import settings
from django.core.cache import cache
from django.db.models import Q
from rest_framework import decorators, response, status, viewsets

from .models import TaskStatus, WorkflowTask
from .serializers import ActSerializer, TaskSerializer
from .services import act, delegating_to


class InboxViewSet(viewsets.ReadOnlyModelViewSet):
    """"My Pending" — per-authority queue (incl. tasks delegated to me)."""

    serializer_class = TaskSerializer

    def list(self, request, *args, **kwargs):
        # brokerless deploys have no beat — sweep SLA breaches lazily,
        # at most once per hour (cache.add is atomic across workers)
        if settings.CELERY_TASK_ALWAYS_EAGER and cache.add("sla_sweep", 1, 3600):
            from .services import escalate_overdue
            escalate_overdue()
        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        qs = WorkflowTask.objects.select_related(
            "stage", "instance__definition", "assignee", "on_behalf_of"
        ).order_by("due_at", "-created_at")
        if self.request.query_params.get("all") == "1" and self.request.user.is_staff:
            return qs
        user = self.request.user
        return qs.filter(
            Q(assignee=user) | Q(assignee__in=delegating_to(user)),
            status=TaskStatus.PENDING,
        )

    @decorators.action(detail=True, methods=["post"])
    def act(self, request, pk=None):
        task = self.get_queryset().filter(pk=pk).first()
        if not task:
            return response.Response({"detail": "Not your pending task."}, status=404)
        s = ActSerializer(data=request.data)
        s.is_valid(raise_exception=True)
        try:
            act(task, request.user, s.validated_data["action"],
                comment=s.validated_data.get("comment", ""),
                payload=s.validated_data.get("payload"),
                ip=request.META.get("REMOTE_ADDR"))
        except ValueError as e:
            return response.Response({"detail": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        return response.Response({"detail": "Done."})
