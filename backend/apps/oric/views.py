import csv

from django.utils import timezone
from django.http import HttpResponse
from rest_framework import decorators, response, status, viewsets

from .models import Publication, VerificationStatus
from .serializers import build_serializer


def _is_oric(user):
    return user.roles.filter(role__in=("ORIC", "ADMIN")).exists()


def _verifier_office(model):
    """Which office verifies this register — config row, ORIC by default."""
    from .models import VerificationOfficeMap
    return (
        VerificationOfficeMap.objects
        .filter(category=model._meta.model_name)
        .values_list("office", flat=True).first()
    ) or "ORIC"


def _can_verify(user, model):
    office = _verifier_office(model)
    return user.roles.filter(role__in=(office, "ADMIN")).exists()


def _csv_safe(value):
    """Prevent spreadsheet formula injection when CSV is opened in Excel/Calc."""
    if value is None:
        return ""
    text = str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@")) else text


def _audit(request, action, obj, after):
    from apps.audit.services import log
    log(request.user, action, obj._meta.label, obj.pk, after=after,
        ip=request.META.get("REMOTE_ADDR"))


def _notify(obj, kind, title, body):
    from apps.notifications.services import notify
    user = getattr(getattr(obj, "employee", None), "user", None)
    if user:
        notify(user, kind, title, body, link="/oric")


class ActivityViewSet(viewsets.ModelViewSet):
    """
    One viewset shape for all ORIC registers:
    - faculty see/edit their own DRAFT+REJECTED rows and submit them (DRAFT->CLAIMED)
    - the verifying office (VerificationOfficeMap, default ORIC) sees
      everything and verifies/rejects CLAIMED rows
    """

    model = None
    serializer_class = None
    search_fields = ("employee__full_name", "employee__p_no", "title")
    filterset_fields = ("status", "year")

    def get_serializer_class(self):
        return build_serializer(self.model)

    def get_queryset(self):
        qs = self.model.objects.select_related("employee").order_by("-year", "-created_at")
        user = self.request.user
        if _can_verify(user, self.model):
            return qs
        return qs.filter(employee__user=user)

    def perform_create(self, serializer):
        from rest_framework.exceptions import ValidationError

        from apps.people.models import Employee
        employee = Employee.objects.filter(user=self.request.user).first()
        if employee is None:
            raise ValidationError({"detail": "No employee record is linked to your account — ORIC records are filed under a faculty/staff profile."})
        serializer.save(employee=employee)

    EDITABLE = (VerificationStatus.DRAFT, VerificationStatus.REJECTED, VerificationStatus.QUERIED)

    def _locked(self, obj):
        if obj.status not in self.EDITABLE:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                f"{obj.get_status_display()} records are locked — the verifying office must query or reject them first.")

    def perform_update(self, serializer):
        self._locked(serializer.instance)
        serializer.save()

    def perform_destroy(self, instance):
        self._locked(instance)
        instance.delete()

    @decorators.action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        obj = self.get_object()
        if obj.status not in (VerificationStatus.DRAFT, VerificationStatus.REJECTED, VerificationStatus.QUERIED):
            return response.Response({"detail": "Already claimed/verified."}, status=400)
        obj.status = VerificationStatus.CLAIMED
        obj.rejection_reason = ""
        obj.save(update_fields=["status", "rejection_reason"])
        _audit(request, "ORIC_SUBMIT", obj, {"status": "CLAIMED"})
        return response.Response({"detail": "Submitted for verification.", "status": obj.status})

    @decorators.action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        office = _verifier_office(self.model)
        if not _can_verify(request.user, self.model):
            return response.Response(
                {"detail": f"{office} office only."}, status=403)
        obj = self.get_object()
        if obj.status != VerificationStatus.CLAIMED:
            return response.Response({"detail": "Only claimed records can be verified."}, status=400)
        obj.status = VerificationStatus.VERIFIED
        obj.rejection_reason = ""
        obj.verified_by = request.user
        obj.verified_at = timezone.now()
        obj.verifying_office = office
        obj.save(update_fields=["status", "rejection_reason", "verified_by", "verified_at", "verifying_office"])
        # SAR A2/D overlap rule: once the MS supervision claim is verified,
        # the linked student article is locked out of Category D.
        if obj._meta.model_name == "supervision" and getattr(obj, "student_article_id", None):
            obj.student_article.claimed_in_a2 = True
            obj.student_article.save(update_fields=["claimed_in_a2"])
        _audit(request, "ORIC_VERIFY", obj, {"status": "VERIFIED"})
        _notify(obj, "ORIC_VERIFIED", "Record verified", f"'{obj}' is verified and now feeds your SAR.")
        return response.Response({"detail": "Verified.", "status": obj.status})

    @decorators.action(detail=True, methods=["post"])
    def query(self, request, pk=None):
        """B6 — office sends record back with a question instead of rejecting."""
        office = _verifier_office(self.model)
        if not _can_verify(request.user, self.model):
            return response.Response({"detail": f"{office} office only."}, status=403)
        obj = self.get_object()
        if obj.status != VerificationStatus.CLAIMED:
            return response.Response({"detail": "Only claimed records can be queried."}, status=400)
        note = (request.data.get("note") or "").strip()
        if not note:
            return response.Response({"detail": "Query note required."}, status=400)
        obj.status = VerificationStatus.QUERIED
        obj.verification_note = note
        obj.save(update_fields=["status", "verification_note"])
        _audit(request, "ORIC_QUERY", obj, {"status": "QUERIED", "note": note})
        _notify(obj, "ORIC_QUERIED", "Verification query", f"'{obj}': {note}")
        return response.Response({"detail": "Queried.", "status": obj.status})

    @decorators.action(detail=False, methods=["post"])
    def harvest(self, request):
        """B4 — DOI auto-harvest: faculty pastes a DOI, machine fetches the rest
        from Crossref. Faculty confirms instead of typing (multi-reports §1.2)."""
        doi = (request.data.get("doi") or "").strip()
        if not doi:
            return response.Response({"detail": "doi required."}, status=400)
        if self.model.__name__ != "Publication":
            return response.Response({"detail": "Harvest applies to publications."}, status=400)
        import urllib.request, json as _json
        url = f"https://api.crossref.org/works/{doi}"
        try:
            with urllib.request.urlopen(url, timeout=10) as r:
                m = _json.loads(r.read())["message"]
        except Exception as e:
            return response.Response({"detail": f"Crossref lookup failed: {e}"}, status=404)
        authors = m.get("author", [])
        pos = ""
        if authors:
            pos = "first" if len(authors) > 1 else "co"
        container = (m.get("container-title") or [""])[0]
        year = None
        for key in ("published-print", "published-online", "issued"):
            parts = m.get(key, {}).get("date-parts")
            if parts and parts[0]:
                year = parts[0][0]
                break
        return response.Response({
            "title": (m.get("title") or [""])[0],
            "journal": container,
            "year": year,
            "doi": m.get("DOI", doi),
            "issn": (m.get("ISSN") or [""])[0],
            "volume": m.get("volume", ""),
            "issue": m.get("issue", ""),
            "pages": m.get("page", ""),
            "publisher": m.get("publisher", ""),
            "month": (m.get("issued", {}).get("date-parts", [[None]])[0] + [None])[1] if m.get("issued") else None,
            "author_position": pos,
            "author_count": len(authors),
            "pub_type": "JOURNAL_IF" if m.get("type") == "journal-article" else "CONFERENCE" if "proceedings" in m.get("type", "") else "JOURNAL_NON_IF",
        })

    @decorators.action(detail=False, methods=["post"])
    def harvest_orcid(self, request):
        """B5 — pull public works from the faculty member's ORCID profile as
        DRAFT publications they confirm instead of typing (public API, no OAuth)."""
        if self.model.__name__ != "Publication":
            return response.Response({"detail": "ORCID harvest applies to publications."}, status=400)
        orcid = (request.data.get("orcid") or "").strip() or getattr(
            getattr(request.user, "employee", None), "orcid", "")
        if not orcid:
            return response.Response({"detail": "Add your ORCID iD to your profile first."}, status=400)
        import urllib.request, json as _json
        emp = getattr(request.user, "employee", None)
        if emp is None:
            return response.Response({"detail": "No employee profile."}, status=400)
        try:
            req = urllib.request.Request(
                f"https://pub.orcid.org/v3.0/{orcid}/works",
                headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as r:
                data = _json.loads(r.read())
        except Exception as e:
            return response.Response({"detail": f"ORCID lookup failed: {e}"}, status=404)
        created = 0
        for group in data.get("group", [])[:50]:
            for summ in group.get("work-summary", []):
                doi = ""
                for ext in summ.get("external-ids", {}).get("external-id", []):
                    if ext.get("external-id-type") == "doi":
                        doi = ext.get("external-id-value", "")
                title = (summ.get("title") or {}).get("title", {}).get("value", "")
                year = ((summ.get("publication-date") or {}).get("year") or {}).get("value")
                journal = (summ.get("journal-title") or {}).get("value", "")
                if not title or not year:
                    continue
                qs = Publication.objects.filter(employee=emp, year=int(year))
                if doi and qs.filter(doi=doi).exists():
                    continue
                if qs.filter(title__iexact=title).exists():
                    continue
                Publication.objects.create(
                    employee=emp, title=title, journal=journal or "", doi=doi,
                    year=int(year), tenant=emp.tenant,
                )
                created += 1
        return response.Response({"detail": f"{created} publications imported as drafts.", "created": created})

    @decorators.action(detail=False, methods=["get"])
    def export(self, request):
        """CSV extract of the scoped+filtered register (ORIC KPI extracts)."""
        rows = self.filter_queryset(self.get_queryset())
        fields = [f.name for f in self.model._meta.fields
                  if f.name not in ("rejection_reason",)]
        resp = HttpResponse(content_type="text/csv")
        resp["Content-Disposition"] = (
            f'attachment; filename="{self.model._meta.model_name}.csv"')
        w = csv.writer(resp)
        w.writerow(["p_no", "employee"] + fields)
        for obj in rows:
            emp = getattr(obj, "employee", None)
            w.writerow(
                [_csv_safe(getattr(emp, "p_no", "")), _csv_safe(getattr(emp, "full_name", ""))]
                + [_csv_safe(getattr(obj, f, "")) for f in fields])
        from apps.audit.services import audit_file_output
        audit_file_output(request, "ORIC_CSV_EXPORT", self.model._meta.label, "",
                          resp.content, extra={"rows": len(rows), "register": self.model._meta.model_name})
        return resp

    @decorators.action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        if not _can_verify(request.user, self.model):
            office = _verifier_office(self.model)
            return response.Response(
                {"detail": f"{office} office only."}, status=403)
        reason = request.data.get("reason", "").strip()
        if not reason:
            return response.Response({"detail": "Rejection requires a reason."}, status=400)
        obj = self.get_object()
        if obj.status != VerificationStatus.CLAIMED:
            return response.Response({"detail": "Only claimed records can be rejected."}, status=400)
        obj.status = VerificationStatus.REJECTED
        obj.rejection_reason = reason
        obj.save(update_fields=["status", "rejection_reason"])
        if obj._meta.model_name == "supervision" and getattr(obj, "student_article_id", None):
            from .models import Supervision
            still_claimed = Supervision.objects.filter(
                student_article_id=obj.student_article_id, status=VerificationStatus.VERIFIED,
            ).exclude(pk=obj.pk).exists()
            if not still_claimed:
                obj.student_article.claimed_in_a2 = False
                obj.student_article.save(update_fields=["claimed_in_a2"])
        _audit(request, "ORIC_REJECT", obj, {"status": "REJECTED", "reason": reason[:200]})
        _notify(obj, "ORIC_REJECTED", "Record rejected", f"'{obj}': {reason}")
        return response.Response({"detail": "Rejected.", "status": obj.status})
