from rest_framework import permissions, viewsets
from django.conf import settings
from django.core.cache import cache
from django.db.models import Q
from rest_framework import decorators, response, status, viewsets

from apps.accounts.permissions import is_tenant_admin

from .models import TaskStatus, WorkflowTask, WorkflowDefinition, WorkflowStage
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
        if self.request.query_params.get("all") == "1" and is_tenant_admin(self.request.user):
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


# ---------- Visual workflow builder: definition + stage management ----------

class WorkflowDefinitionViewSet(viewsets.ModelViewSet):
    """Tenant admins design approval chains here. Stages are edited inline —
    the nested `stages` list is the single write format, ordered by array position."""
    serializer_class = None  # set below
    permission_classes = [permissions.IsAuthenticated]

    def check_permissions(self, request):
        super().check_permissions(request)
        ok = is_tenant_admin(request.user)
        if not ok:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("University admins only.")

    def get_queryset(self):
        return WorkflowDefinition.objects.prefetch_related("stages").order_by("doc_type", "-version")

    def get_serializer_class(self):
        from rest_framework import serializers as s

        class StageS(s.ModelSerializer):
            class Meta:
                model = WorkflowStage
                exclude = ("definition", "tenant")
                extra_kwargs = {"id": {"read_only": False, "required": False}}

        class DefS(s.ModelSerializer):
            stages = StageS(many=True)

            class Meta:
                model = WorkflowDefinition
                exclude = ("tenant",)

            def create(self, validated):
                stages = validated.pop("stages", [])
                obj = WorkflowDefinition.objects.create(**validated)
                for i, st in enumerate(stages):
                    st.pop("id", None)
                    WorkflowStage.objects.create(definition=obj, order=i + 1, **st)
                return obj

            def update(self, inst, validated):
                stages = validated.pop("stages", None)
                for k, v in validated.items():
                    setattr(inst, k, v)
                inst.save()
                if stages is not None:
                    inst.stages.all().delete()
                    for i, st in enumerate(stages):
                        st.pop("id", None)
                        WorkflowStage.objects.create(definition=inst, order=i + 1, **st)
                return inst

        return DefS

    def perform_create(self, serializer):
        serializer.save()
