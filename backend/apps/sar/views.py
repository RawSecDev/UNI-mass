from django.db import models
from django.utils import timezone
from rest_framework import decorators, response, status, viewsets

from apps.people.models import Employee
from apps.workflow.services import start_workflow

from .engine import prefill_sar, resolve_outcome, score_sar
from .models import EvaluationCycle, PenPicture, SAR, SARStatus, SARValue
from .serializers import (
    CycleSerializer, SARSerializer, SARValueInputSerializer, TemplateSerializer,
)


class CycleViewSet(viewsets.ModelViewSet):
    queryset = EvaluationCycle.objects.select_related("template")
    serializer_class = CycleSerializer
    filterset_fields = ("status",)


class SARViewSet(viewsets.ModelViewSet):
    serializer_class = SARSerializer
    filterset_fields = ("status", "cycle", "employee")
    search_fields = ("employee__full_name", "employee__p_no")

    def get_queryset(self):
        qs = SAR.objects.select_related("employee", "cycle", "cycle__template").prefetch_related("values")
        if self.request.user.is_staff or self.request.query_params.get("all") == "1":
            return qs
        return qs.filter(employee__user=self.request.user)

    @decorators.action(detail=True, methods=["post"])
    def save_values(self, request, pk=None):
        """Bulk upsert claimed values (autosave)."""
        sar = self.get_object()
        if sar.status not in (SARStatus.DRAFT, SARStatus.RETURNED, SARStatus.REOPENED):
            return response.Response({"detail": "SAR is not editable."}, status=400)
        items = SARValueInputSerializer(data=request.data.get("values", []), many=True)
        items.is_valid(raise_exception=True)
        for d in items.validated_data:
            SARValue.objects.update_or_create(
                sar=sar, parameter_id=d["parameter"],
                defaults={
                    "number": d.get("number"),
                    "amount_million": d.get("amount_million"),
                    "option_value": d.get("option_value", ""),
                    "text": d.get("text", ""),
                    "rows": d.get("rows", []),
                },
            )
        return response.Response(SARSerializer(sar).data)

    @decorators.action(detail=True, methods=["post"])
    def prefill(self, request, pk=None):
        sar = self.get_object()
        result = prefill_sar(sar)
        return response.Response(result)

    @decorators.action(detail=True, methods=["get"])
    def score(self, request, pk=None):
        sar = self.get_object()
        breakdown = score_sar(sar)
        pen = sar.pen_pictures.aggregate(t=models.Sum("marks"))["t"]
        outcome = resolve_outcome(sar, breakdown["grand"], pen)
        return response.Response({**breakdown, "outcome": outcome})

    @decorators.action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        sar = self.get_object()
        if sar.status != SARStatus.DRAFT:
            return response.Response({"detail": "SAR already submitted."}, status=400)
        # score + persist claimed totals before routing
        breakdown = score_sar(sar)
        sar.total_claimed = breakdown["grand"]
        instance = start_workflow(sar, submitted_by=request.user, doc_type="SAR")
        sar.workflow_instance = instance
        sar.status = SARStatus.SUBMITTED
        sar.submitted_at = timezone.now()
        sar.save(update_fields=["workflow_instance", "status", "submitted_at", "total_claimed"])
        return response.Response(SARSerializer(sar).data)

    @decorators.action(detail=True, methods=["post"])
    def pen_picture(self, request, pk=None):
        """Authority writes G1/G2/G3 marks + comments. Confidential."""
        sar = self.get_object()
        stage_key = request.data.get("stage_key")
        marks = request.data.get("marks")
        comments = request.data.get("comments", "")
        if stage_key not in ("G1", "G2", "G3", "G"):
            return response.Response({"detail": "Invalid stage_key."}, status=400)
        PenPicture.objects.update_or_create(
            sar=sar, stage_key=stage_key,
            defaults={"author": request.user, "marks": marks, "comments": comments},
        )
        return response.Response({"detail": "Saved."})


class TemplateViewSet(viewsets.ReadOnlyModelViewSet):
    from apps.forms.models import FormTemplate
    queryset = FormTemplate.objects.filter(is_active=True)
    serializer_class = TemplateSerializer
