from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.utils import timezone
from rest_framework import decorators, parsers, response, status, viewsets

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
        # my own SARs + SARs sitting in my authority inbox (pending task on me)
        from apps.workflow.models import TaskStatus, WorkflowTask
        on_my_desk = WorkflowTask.objects.filter(
            assignee=self.request.user, status=TaskStatus.PENDING,
            instance__subject_type__model="sar",
        ).values_list("instance__subject_id", flat=True)
        return qs.filter(
            models.Q(employee__user=self.request.user) | models.Q(pk__in=list(on_my_desk))
        ).distinct()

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
        from apps.audit.services import log
        log(request.user, "SAR_SUBMIT", "SAR", sar.pk,
            after={"total_claimed": float(sar.total_claimed or 0)},
            ip=request.META.get("REMOTE_ADDR"))
        return response.Response(SARSerializer(sar).data)

    @decorators.action(detail=True, methods=["post"])
    def save_verified(self, request, pk=None):
        """Authority (HoD/Dean) writes verified scores + comments per parameter."""
        sar = self.get_object()
        if sar.employee.user_id == request.user.id:
            return response.Response({"detail": "Authorities verify, not the subject."}, status=403)
        items = request.data.get("values", [])
        if not isinstance(items, list):
            return response.Response({"detail": "values must be a list."}, status=400)
        for d in items:
            SARValue.objects.filter(sar=sar, parameter_id=d.get("parameter")).update(
                verified_score=d.get("verified_score"),
                verifier_comment=d.get("verifier_comment", ""),
            )
        from decimal import Decimal
        breakdown = score_sar(sar)
        # verified grand = sum of verified (fallback claimed) capped per section
        sec_totals = {}
        for key, p in breakdown["params"].items():
            v = p["verified"] if p["verified"] is not None else p["claimed"]
            sec_totals[p["section"]] = sec_totals.get(p["section"], Decimal("0")) + Decimal(str(v))
        verified_grand = Decimal("0")
        for skey, total in sec_totals.items():
            cap = breakdown["sections"].get(skey, {}).get("max") or 0
            verified_grand += min(total, Decimal(str(cap)))
        pen = sar.pen_pictures.aggregate(t=models.Sum("marks"))["t"]
        sar.pen_picture_total = pen
        sar.total_verified = verified_grand
        outcome = resolve_outcome(sar, verified_grand, pen)
        sar.grade_label = outcome["grade_label"]
        sar.increment_eligible = outcome["increment_eligible"]
        sar.appreciation_letter = outcome["appreciation_letter"]
        sar.extra_increment = outcome["extra_increment"]
        sar.save(update_fields=[
            "pen_picture_total", "total_verified", "grade_label",
            "increment_eligible", "appreciation_letter", "extra_increment",
        ])
        return response.Response(SARSerializer(sar).data)

    @decorators.action(detail=True, methods=["get"], url_path="dossier")
    def dossier(self, request, pk=None):
        """Official SAR proforma PDF."""
        sar = self.get_object()
        import io
        from django.http import FileResponse
        from .dossier import generate_dossier_pdf
        pdf = generate_dossier_pdf(sar)
        return FileResponse(
            io.BytesIO(pdf), as_attachment=True,
            filename=f"SAR-{sar.cycle.name.replace(' ', '')}-{sar.employee.p_no}.pdf",
            content_type="application/pdf",
        )

    @decorators.action(detail=True, methods=["post"], url_path="evidence")
    def upload_evidence(self, request, pk=None):
        """Upload a file + link it to a parameter's SARValue in one call."""
        sar = self.get_object()
        blob = request.FILES.get("file")
        param_id = request.data.get("parameter")
        if not blob or not param_id:
            return response.Response({"detail": "file and parameter are required."}, status=400)
        value = sar.values.filter(parameter_id=param_id).first()
        if not value:
            value = SARValue.objects.create(sar=sar, parameter_id=param_id)
        from apps.evidence.models import EvidenceFile, EvidenceLink, EvidenceVersion
        f = EvidenceFile.objects.create(
            owner=request.user, original_name=blob.name,
            mime_type=blob.content_type or "", size_bytes=blob.size,
        )
        EvidenceVersion.objects.create(file=f, blob=blob)
        EvidenceLink.objects.create(
            file=f, content_type=ContentType.objects.get_for_model(SARValue),
            object_id=str(value.pk), label="SAR evidence",
        )
        from apps.audit.services import log
        log(request.user, "EVIDENCE_UPLOAD", "SARValue", str(value.pk),
            after={"file": blob.name, "sar": str(sar.pk)}, ip=request.META.get("REMOTE_ADDR"))
        return response.Response({"detail": "Uploaded.", "file_id": str(f.pk), "value_id": str(value.pk)})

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
        from apps.audit.services import log
        log(request.user, "PEN_PICTURE", "SAR", sar.pk,
            after={"stage_key": stage_key, "marks": marks},
            ip=request.META.get("REMOTE_ADDR"))
        return response.Response({"detail": "Saved."})


class TemplateViewSet(viewsets.ReadOnlyModelViewSet):
    from apps.forms.models import FormTemplate
    queryset = FormTemplate.objects.filter(is_active=True)
    serializer_class = TemplateSerializer
