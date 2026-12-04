import csv

from django.utils import timezone
from django.http import HttpResponse
from rest_framework import decorators, response, status, viewsets

from .models import VerificationStatus
from .serializers import build_serializer


def _is_oric(user):
    return user.is_staff or user.roles.filter(role="ORIC").exists()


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
    return user.is_staff or user.roles.filter(role=office).exists()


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
        qs = self.model.objects.select_related("employee")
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

    @decorators.action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        obj = self.get_object()
        if obj.status not in (VerificationStatus.DRAFT, VerificationStatus.REJECTED):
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
        _audit(request, "ORIC_VERIFY", obj, {"status": "VERIFIED"})
        _notify(obj, "ORIC_VERIFIED", "Record verified", f"'{obj}' is verified and now feeds your SAR.")
        return response.Response({"detail": "Verified.", "status": obj.status})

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
                [getattr(emp, "p_no", ""), getattr(emp, "full_name", "")]
                + [getattr(obj, f, "") for f in fields])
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
        obj.status = VerificationStatus.REJECTED
        obj.rejection_reason = reason
        obj.save(update_fields=["status", "rejection_reason"])
        _audit(request, "ORIC_REJECT", obj, {"status": "REJECTED", "reason": reason[:200]})
        _notify(obj, "ORIC_REJECTED", "Record rejected", f"'{obj}': {reason}")
        return response.Response({"detail": "Rejected.", "status": obj.status})
