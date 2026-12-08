import csv

from django.contrib.contenttypes.models import ContentType
from django.db import models
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import decorators, response, viewsets

from apps.accounts.permissions import is_tenant_admin
from apps.people.models import Employee
from apps.workflow.services import start_workflow

from .engine import prefill_sar, resolve_outcome, score_sar
from .models import SAR, EvaluationCycle, PenPicture, SARStatus, SARValue
from .serializers import (
    CycleSerializer,
    SARSerializer,
    SARValueInputSerializer,
    TemplateSerializer,
    pen_picture_mode,
)


def _stage_authority_role(stage):
    """Best-effort authority vocabulary for configurable workflow stages."""
    if not stage:
        return ""
    if getattr(stage, "post_kind", ""):
        return stage.post_kind
    if getattr(stage, "role", ""):
        return stage.role
    key = (stage.key or "").lower()
    if "hod" in key or "chair" in key:
        return "HOD"
    if "dean" in key:
        return "DEAN"
    if "vc" in key or "vice" in key:
        return "VC"
    if "principal" in key:
        return "PRINCIPAL"
    return ""


def _allowed_pen_keys(employee, stage_key):
    """Category-G delegation matrix from the proforma."""
    mode = pen_picture_mode(employee)
    if mode == "VC_ALL":
        return {"G"} if stage_key == "vc_review" else set()
    if mode == "DEAN_G1_G2":
        return {"G1", "G2"} if stage_key == "dean_review" else set()
    return {
        "hod_review": {"G1"},
        "dean_review": {"G2"},
        "vc_review": {"G3"},
    }.get(stage_key, set())


PEN_CAPS = {"G1": 5, "G2": 3, "G3": 2, "G": 10}


def D0(x):
    from decimal import Decimal
    return Decimal(str(x))


class CycleViewSet(viewsets.ModelViewSet):
    queryset = EvaluationCycle.objects.select_related("template")
    serializer_class = CycleSerializer
    filterset_fields = ("status",)


class SARViewSet(viewsets.ModelViewSet):
    serializer_class = SARSerializer
    filterset_fields = ("status", "cycle", "employee")
    search_fields = ("employee__full_name", "employee__p_no")

    def get_queryset(self):
        qs = SAR.objects.select_related(
            "employee", "cycle", "cycle__template"
        ).prefetch_related("values").order_by("-created_at")
        user = self.request.user
        if is_tenant_admin(user):
            return qs
        if self.request.query_params.get("all") == "1":
            # jurisdiction-scoped "all" (MASTER_PLAN §6.5): uni-wide roles see
            # everything; Dean → own faculty; HoD → own department; anyone
            # else falls through to their desk-scoped list
            if user.roles.filter(role__in=(
                    "VC", "REGISTRAR", "ORIC", "AUDITOR", "GRIEVANCE")).exists():
                return qs
            emp = Employee.objects.filter(user=user).first()
            if emp and user.roles.filter(role="DEAN").exists() and emp.faculty_id:
                return qs.filter(employee__faculty_id=emp.faculty_id)
            if emp and user.roles.filter(role="HOD").exists() and emp.org_unit_id:
                return qs.filter(employee__org_unit_id=emp.org_unit_id)
        # my own SARs + SARs on my desk now + SARs I've acted on before
        from apps.workflow.models import TaskStatus, WorkflowTask
        sar_instances = WorkflowTask.objects.filter(
            models.Q(assignee=self.request.user, status=TaskStatus.PENDING)
            | models.Q(actions__actor=self.request.user),
            instance__subject_type__model="sar",
        ).values_list("instance__subject_id", flat=True)
        return qs.filter(
            models.Q(employee__user=self.request.user)
            | models.Q(pk__in=list(sar_instances))
        ).distinct()

    @decorators.action(detail=False, methods=["get"])
    def export(self, request):
        """CSV extract of SAR results — authorities only (Dean/VC/Registrar/ORIC/admin)."""
        user = request.user
        allowed = is_tenant_admin(user) or user.roles.filter(
            role__in=("DEAN", "VC", "REGISTRAR", "ORIC", "ADMIN", "AUDITOR")).exists()
        if not allowed:
            return response.Response({"detail": "Authority only."}, status=403)
        qs = SAR.objects.select_related(
            "employee", "employee__org_unit", "cycle").annotate(
            pen_total=models.Sum("pen_pictures__marks"))
        if cycle := request.query_params.get("cycle"):
            qs = qs.filter(cycle_id=cycle)
        if s := request.query_params.get("status"):
            qs = qs.filter(status=s)
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = 'attachment; filename="sar-results.csv"'
        w = csv.writer(resp)
        w.writerow(["p_no", "name", "department", "cycle", "status",
                    "claimed_total", "verified_total", "pen_total",
                    "grade", "increment", "appreciation", "extra_increment",
                    "submitted_at", "locked_at"])
        for s_obj in qs:
            pen = s_obj.pen_total
            outcome = resolve_outcome(
                s_obj,
                s_obj.total_verified if s_obj.total_verified is not None
                else (s_obj.total_claimed or 0), pen)
            emp = s_obj.employee
            w.writerow([
                emp.p_no, emp.full_name,
                getattr(emp.org_unit, "name", ""), str(s_obj.cycle),
                s_obj.status, s_obj.total_claimed, s_obj.total_verified,
                pen or 0, outcome.get("grade_label", ""),
                outcome.get("increment_eligible"), outcome.get("appreciation_letter"),
                outcome.get("extra_increment"),
                s_obj.submitted_at, s_obj.locked_at,
            ])
        return resp

    @decorators.action(detail=True, methods=["post"])
    def save_values(self, request, pk=None):
        """Bulk upsert claimed values (autosave)."""
        sar = self.get_object()
        if sar.status not in (SARStatus.DRAFT, SARStatus.RETURNED, SARStatus.REOPENED):
            return response.Response({"detail": "SAR is not editable."}, status=400)
        if sar.employee.user_id != request.user.id and not is_tenant_admin(request.user):
            return response.Response({"detail": "Only the subject can edit context fields."}, status=403)
        items = SARValueInputSerializer(data=request.data.get("values", []), many=True)
        items.is_valid(raise_exception=True)
        from apps.forms.models import FormParameter
        params = {
            str(p.id): p for p in FormParameter.objects.filter(
                id__in=[d["parameter"] for d in items.validated_data],
                section__template=sar.cycle.template,
            )
        }
        bad = [
            p.label for p in params.values()
            if p.data_source != "MANUAL"
        ]
        if bad:
            return response.Response(
                {"detail": "These fields are generated or authority-awarded, not self-entered: "
                           + ", ".join(bad[:4])}, status=400)
        for d in items.validated_data:
            SARValue.objects.update_or_create(
                sar=sar, parameter_id=d["parameter"],
                defaults={
                    "number": d.get("number"),
                    "amount_million": d.get("amount_million"),
                    "option_value": d.get("option_value", ""),
                    "text": d.get("text", ""),
                    "rows": d.get("rows", []),
                    "source": "MANUAL",
                },
            )
        return response.Response(SARSerializer(sar).data)

    @decorators.action(detail=True, methods=["post"])
    def prefill(self, request, pk=None):
        sar = self.get_object()
        if sar.status not in (SARStatus.DRAFT, SARStatus.RETURNED, SARStatus.REOPENED):
            return response.Response({"detail": "SAR is not editable."}, status=400)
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
        if sar.status not in (SARStatus.DRAFT, SARStatus.RETURNED, SARStatus.REOPENED):
            return response.Response({"detail": "SAR already submitted."}, status=400)
        from apps.people.views import profile_completeness
        pct, missing = profile_completeness(sar.employee)
        if missing:
            return response.Response(
                {"detail": f"Profile incomplete ({pct}%). "
                           f"Complete: {', '.join(missing)}",
                 "completeness": {"percent": pct, "missing": missing}},
                status=400)
        dl = sar.cycle.deadlines.filter(stage_key="faculty").first()
        if dl and timezone.now().date() > dl.due_date and not dl.allow_late:
            return response.Response(
                {"detail": f"Faculty submission closed on {dl.due_date}."}, status=400
            )
        # refresh ACTIVITY-sourced values before deciding whether the report is empty —
        # the datapool, not hand-entered proforma fields, is the source of truth.
        prefill_stats = prefill_sar(sar)
        # empty reports must not be sent — at least one parameter filled.
        # Trust the prefill result as well as stored columns: ACTIVITY rows are the
        # datapool claims and may have just been materialized in this request.
        from django.db.models import Q
        has_filled = bool(prefill_stats.get("created") or prefill_stats.get("updated")) or sar.values.filter(
            Q(number__isnull=False) | Q(amount_million__isnull=False) |
            Q(option_value__gt="") | Q(text__gt="")
        ).exists() or sar.values.exclude(rows=[]).exists()
        if not has_filled:
            return response.Response(
                {"detail": "Cannot submit an empty SAR — fill at least "
                           "one parameter first."}, status=400)
        # evidence-required parameters must carry either an attached SAR evidence
        # link or row-level evidence captured on the underlying verified record
        missing_ev = []
        for v in sar.values.filter(parameter__requires_evidence=True).select_related("parameter"):
            has_link = v.links.exists()
            has_record_evidence = any(
                (row or {}).get("evidence_url") for row in (v.rows or [])
            )
            if not has_link and not has_record_evidence:
                missing_ev.append(v.parameter.label)
        if missing_ev:
            return response.Response(
                {"detail": "Evidence required for: "
                           + ", ".join(missing_ev[:5])}, status=400)
        # cancel stale pending tasks from a previous instance (e.g. after RETURN)
        from apps.workflow.models import TaskStatus, WorkflowTask
        WorkflowTask.objects.filter(
            status=TaskStatus.PENDING,
            instance__subject_type__model="sar",
            instance__subject_id=str(sar.pk),
        ).update(status=TaskStatus.CANCELLED)
        breakdown = score_sar(sar)
        if not breakdown["grand"]:
            return response.Response(
                {"detail": "SAR total is 0 — nothing to evaluate."}, status=400)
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
        # only the current desk-holder may write verified scores — acting
        # once does not grant permanent edit rights (pen_picture has the
        # same gate)
        from apps.workflow.models import TaskStatus, WorkflowTask
        holds_desk = WorkflowTask.objects.filter(
            assignee=request.user, status=TaskStatus.PENDING,
            instance__subject_type__model="sar", instance__subject_id=str(sar.pk),
        ).exists()
        if not holds_desk and not is_tenant_admin(request.user):
            return response.Response(
                {"detail": "Only the authority with this SAR on their desk "
                           "may write verified scores."}, status=403)
        items = request.data.get("values", [])
        if not isinstance(items, list):
            return response.Response({"detail": "values must be a list."}, status=400)

        from decimal import Decimal, InvalidOperation
        from apps.forms.models import FormParameter
        param_ids = [d.get("parameter") for d in items if isinstance(d, dict)]
        params = {
            str(p.id): p for p in FormParameter.objects.filter(
                id__in=param_ids, section__template=sar.cycle.template)
        }
        errors = []
        pending_task = WorkflowTask.objects.filter(
            assignee=request.user, status=TaskStatus.PENDING,
            instance__subject_type__model="sar", instance__subject_id=str(sar.pk),
        ).select_related("stage").first()
        stage_role = _stage_authority_role(pending_task.stage if pending_task else None)
        cleaned = []
        for d in items:
            if not isinstance(d, dict):
                errors.append("Malformed value row.")
                continue
            p = params.get(str(d.get("parameter")))
            if not p:
                errors.append("Unknown parameter.")
                continue
            raw_score = d.get("verified_score")
            if raw_score in (None, ""):
                score = None
            else:
                try:
                    score = Decimal(str(raw_score))
                except (InvalidOperation, TypeError):
                    errors.append(f"{p.label}: invalid score.")
                    continue
                if score < 0:
                    errors.append(f"{p.label}: score cannot be negative.")
                    continue
                max_score = (p.rule or {}).get("cap_score") or p.cap
                # AUTHORITY rows are direct awarded marks; their weight is not a multiplier.
                if p.data_source == "AUTHORITY" and max_score is None:
                    max_score = p.weight
                if max_score is not None and score > D0(max_score):
                    errors.append(f"{p.label}: score exceeds its {max_score}-mark cap.")
                    continue
            comment = d.get("verifier_comment", "")
            existing = sar.values.filter(parameter=p).first()
            unchanged = existing and (
                score == existing.verified_score and comment == (existing.verifier_comment or "")
            )
            if unchanged:
                continue  # later desks may echo earlier verified values back unchanged
            if p.data_source == "AUTHORITY":
                if (p.rule or {}).get("pen_picture"):
                    errors.append(f"{p.label}: use the confidential pen-picture input, not verified scores.")
                    continue
                expected = (p.verifier_role or "").upper()
                if expected and stage_role != expected and not is_tenant_admin(request.user):
                    errors.append(
                        f"{p.label}: awarded by {expected}; this desk is {stage_role or 'not that authority'}.")
                    continue
            elif score and score > 0:
                has_claim = existing and (
                    existing.number not in (None, 0) or existing.amount_million not in (None, 0)
                    or bool(existing.rows)
                )
                if not has_claim:
                    errors.append(f"{p.label}: no verified datapool claim exists to score.")
                    continue
            cleaned.append((p, score, comment))
        if errors:
            return response.Response({"detail": " ".join(errors[:5])}, status=400)
        for p, score, comment in cleaned:
            SARValue.objects.update_or_create(
                sar=sar, parameter=p,
                defaults={"verified_score": score, "verifier_comment": comment},
            )
        breakdown = score_sar(sar)
        # verified grand = sum of verified (fallback claimed) capped per section
        sec_totals = {}
        for key, p in breakdown["params"].items():
            v = p["verified"] if p["verified"] is not None else p["claimed"]
            sec_totals[p["section"]] = sec_totals.get(p["section"], Decimal(0)) + Decimal(str(v))
        verified_grand = Decimal(0)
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
        if sar.status not in (SARStatus.DRAFT, SARStatus.RETURNED, SARStatus.REOPENED):
            return response.Response({"detail": "SAR is not editable."}, status=400)
        blob = request.FILES.get("file")
        param_id = request.data.get("parameter")
        if not blob or not param_id:
            return response.Response({"detail": "file and parameter are required."}, status=400)
        from apps.evidence.views import validate_upload
        if err := validate_upload(blob):
            return response.Response({"detail": err}, status=400)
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

    @decorators.action(detail=True, methods=["post"], url_path="evidence_url")
    def attach_evidence_url(self, request, pk=None):
        """Attach an external link as evidence on a parameter — journal page,
        DOI, LMS course link, NCBI accession, conference page…"""
        sar = self.get_object()
        if sar.status not in (SARStatus.DRAFT, SARStatus.RETURNED, SARStatus.REOPENED):
            return response.Response({"detail": "SAR is not editable."}, status=400)
        url = (request.data.get("url") or "").strip()
        param_id = request.data.get("parameter")
        if not url or not param_id:
            return response.Response(
                {"detail": "url and parameter are required."}, status=400)
        import re
        from urllib.parse import urlparse
        if "://" not in url:
            # bare domain pasted — assume https; but "scheme:payload" inputs
            # (javascript:, data:, mailto:) must not be laundered into https
            head = url.split("/", 1)[0]
            if ":" in head and not re.match(r"^[^/]*:\d", url):
                return response.Response(
                    {"detail": "URL must start with http:// or https://"},
                    status=400)
            url = "https://" + url
        if urlparse(url).scheme not in ("http", "https"):
            return response.Response(
                {"detail": "URL must start with http:// or https://"}, status=400)
        value = sar.values.filter(parameter_id=param_id).first()
        if not value:
            value = SARValue.objects.create(sar=sar, parameter_id=param_id)
        from apps.evidence.models import EvidenceLink
        EvidenceLink.objects.create(
            file=None, url=url,
            content_type=ContentType.objects.get_for_model(SARValue),
            object_id=str(value.pk),
            label=(request.data.get("label") or "external link")[:120],
        )
        from apps.audit.services import log
        log(request.user, "EVIDENCE_URL", "SARValue", str(value.pk),
            after={"url": url[:200], "sar": str(sar.pk)},
            ip=request.META.get("REMOTE_ADDR"))
        return response.Response({"detail": "Link attached.", "value_id": str(value.pk)})

    @decorators.action(detail=True, methods=["post"])
    def remove_evidence(self, request, pk=None):
        """Remove an attached evidence link/file — owner only, while editable."""
        sar = self.get_object()
        if sar.status not in (SARStatus.DRAFT, SARStatus.RETURNED, SARStatus.REOPENED):
            return response.Response({"detail": "SAR is not editable."}, status=400)
        link_id = request.data.get("link_id")
        if not link_id:
            return response.Response({"detail": "link_id required."}, status=400)
        from apps.evidence.models import EvidenceLink
        deleted, _ = EvidenceLink.objects.filter(
            id=link_id, object_id__in=[str(v) for v in sar.values.values_list("id", flat=True)]
        ).delete()
        if not deleted:
            return response.Response({"detail": "Evidence not found on this SAR."}, status=404)
        from apps.audit.services import log
        log(request.user, "EVIDENCE_REMOVE", "SAR", str(sar.pk),
            after={"link_id": str(link_id)},
            ip=request.META.get("REMOTE_ADDR"))
        return response.Response({"detail": "Evidence removed."})

    @decorators.action(detail=True, methods=["post"])
    def pen_picture(self, request, pk=None):
        """Authority writes G1/G2/G3 marks + comments. Confidential.
        Only the current desk-holder (pending task assignee) may write,
        and only the stage matching their task's stage."""
        sar = self.get_object()
        stage_key = request.data.get("stage_key")
        marks = request.data.get("marks")
        comments = request.data.get("comments", "")
        if stage_key not in ("G1", "G2", "G3", "G"):
            return response.Response({"detail": "Invalid stage_key."}, status=400)
        # must hold a pending authority task on this SAR
        from apps.workflow.models import TaskStatus, WorkflowTask
        task = WorkflowTask.objects.filter(
            assignee=request.user, status=TaskStatus.PENDING,
            instance__subject_type__model="sar", instance__subject_id=str(sar.pk),
        ).select_related("stage").first()
        if not task and not is_tenant_admin(request.user):
            return response.Response(
                {"detail": "Only the authority with this SAR on their desk "
                           "may write the pen picture."}, status=403)
        # Proforma delegation matrix: normally HoD→G1, Dean→G2, VC→G3;
        # Professors are marked entirely by the VC (G/10), and when an
        # Associate Professor's HoD is also an Associate Professor the Dean
        # writes both G1 and G2.
        try:
            marks_d = D0(marks)
        except Exception:
            return response.Response({"detail": "marks must be numeric."}, status=400)
        if marks_d < 0 or marks_d > D0(PEN_CAPS[stage_key]):
            return response.Response(
                {"detail": f"{stage_key} marks must be between 0 and {PEN_CAPS[stage_key]}."},
                status=400)
        allowed = _allowed_pen_keys(sar.employee, task.stage.key if task else "")
        if task and stage_key not in allowed:
            label = ", ".join(sorted(allowed)) or "no pen-picture component"
            return response.Response(
                {"detail": f"At {task.stage.label}, the proforma assigns {label} for this faculty member."},
                status=400)
        if not task and not is_tenant_admin(request.user):
            return response.Response({"detail": "Not authorized."}, status=403)
        if not task and is_tenant_admin(request.user):
            # staff support edits still cannot violate the delegation shape
            mode = pen_picture_mode(sar.employee)
            valid = {"VC_ALL": {"G"}, "DEAN_G1_G2": {"G1", "G2"}}.get(mode, {"G1", "G2", "G3"})
            if stage_key not in valid:
                return response.Response(
                    {"detail": "Invalid pen-picture stage for this faculty member's delegation rule."},
                    status=400)
        existing = PenPicture.objects.filter(sar=sar, stage_key=stage_key).first()
        if existing:
            existing.author = request.user
            existing.marks = marks_d
            existing.comments = comments
            existing.save(update_fields=["author", "marks", "comments", "updated_at"])
        else:
            PenPicture.objects.create(
                sar=sar, stage_key=stage_key,
                author=request.user, marks=marks_d, comments=comments,
            )
        from apps.audit.services import log
        log(request.user, "PEN_PICTURE", "SAR", sar.pk,
            after={"stage_key": stage_key, "marks": marks},
            ip=request.META.get("REMOTE_ADDR"))
        return response.Response({"detail": "Saved."})


    @decorators.action(detail=True, methods=["post"])
    def request_reopen(self, request, pk=None):
        """Faculty asks to reopen their locked/returned SAR — reason mandatory."""
        sar = self.get_object()
        if sar.employee.user_id != request.user.id:
            return response.Response({"detail": "Only the subject can request reopen."}, status=403)
        if sar.status not in (SARStatus.LOCKED, SARStatus.RETURNED, SARStatus.DISQUALIFIED):
            return response.Response({"detail": "Only a finalized SAR can be reopened."}, status=400)
        reason = request.data.get("reason", "").strip()
        if not reason:
            return response.Response({"detail": "Reason required."}, status=400)
        if sar.reopen_requests.filter(approved__isnull=True).exists():
            return response.Response({"detail": "A reopen request is already pending."}, status=400)
        from .models import ReopenRequest
        ReopenRequest.objects.create(sar=sar, requested_by=request.user, reason=reason)
        return response.Response({"detail": "Reopen requested."})

    @decorators.action(detail=True, methods=["post"])
    def decide_reopen(self, request, pk=None):
        """Authority (Dean/VC/staff/grievance role) approves or rejects a reopen request."""
        sar = SAR.objects.filter(pk=pk).first()  # bypass scoped qs — role authorizes
        if not sar:
            return response.Response({"detail": "Not found."}, status=404)
        allowed = is_tenant_admin(request.user) or request.user.roles.filter(
            role__in=["DEAN", "VC", "REGISTRAR", "GRIEVANCE"]
        ).exists()
        if not allowed:
            return response.Response({"detail": "Not authorized."}, status=403)
        uni_wide = is_tenant_admin(request.user) or request.user.roles.filter(
            role__in=("VC", "REGISTRAR", "GRIEVANCE")).exists()
        if not uni_wide:  # a Dean decides only within their own faculty
            me = Employee.objects.filter(user=request.user).first()
            if not me or me.faculty_id != sar.employee.faculty_id:
                return response.Response(
                    {"detail": "Outside your faculty's jurisdiction."}, status=403)
        req = sar.reopen_requests.filter(approved__isnull=True).order_by("-created_at").first()
        if not req:
            return response.Response({"detail": "No pending reopen request."}, status=400)
        approve = bool(request.data.get("approve"))
        req.approved = approve
        req.decided_by = request.user
        req.save(update_fields=["approved", "decided_by"])
        if approve:
            sar.status = SARStatus.REOPENED
            sar.save(update_fields=["status"])
        from apps.notifications.services import notify
        owner = sar.employee.user
        if owner:
            notify(owner, "REOPEN", f"SAR reopen {'approved' if approve else 'rejected'}",
                   request.data.get("comment", req.reason), link="/sar")
        return response.Response({"detail": "Decided.", "approved": approve})

    @decorators.action(detail=True, methods=["post"])
    def grieve(self, request, pk=None):
        """Faculty files a grievance against their finalized SAR."""
        sar = self.get_object()
        if sar.employee.user_id != request.user.id:
            return response.Response({"detail": "Only the subject can grieve."}, status=403)
        complaint = request.data.get("complaint", "").strip()
        if not complaint:
            return response.Response({"detail": "Complaint text required."}, status=400)
        if sar.grievances.filter(decided_at__isnull=True).exists():
            return response.Response({"detail": "A grievance is already open."}, status=400)
        from .models import SARGrievance
        SARGrievance.objects.create(sar=sar, filed_by=request.user, complaint=complaint)
        return response.Response({"detail": "Grievance filed."})

    @decorators.action(detail=True, methods=["post"])
    def decide_grievance(self, request, pk=None):
        sar = SAR.objects.filter(pk=pk).first()  # bypass scoped qs — role authorizes
        if not sar:
            return response.Response({"detail": "Not found."}, status=404)
        allowed = is_tenant_admin(request.user) or request.user.roles.filter(
            role__in=["GRIEVANCE", "VC", "REGISTRAR"]
        ).exists()
        if not allowed:
            return response.Response({"detail": "Not authorized."}, status=403)
        g = sar.grievances.filter(decided_at__isnull=True).order_by("-created_at").first()
        if not g:
            return response.Response({"detail": "No open grievance."}, status=400)
        g.outcome = request.data.get("outcome", "")
        g.decided_at = timezone.now()
        g.save(update_fields=["outcome", "decided_at"])
        from apps.notifications.services import notify
        if g.filed_by:
            notify(g.filed_by, "GRIEVANCE", "Grievance decided", g.outcome, link="/sar")
        return response.Response({"detail": "Decided."})


class TemplateViewSet(viewsets.ReadOnlyModelViewSet):
    from apps.forms.models import FormTemplate
    queryset = FormTemplate.objects.filter(is_active=True).order_by("name")
    serializer_class = TemplateSerializer
