from rest_framework import decorators, response, status, viewsets

from .models import VerificationStatus
from .serializers import build_serializer


def _is_oric(user):
    return user.is_staff or user.roles.filter(role="ORIC").exists()


class ActivityViewSet(viewsets.ModelViewSet):
    """
    One viewset shape for all ORIC registers:
    - faculty see/edit their own DRAFT+REJECTED rows and submit them (DRAFT->CLAIMED)
    - ORIC officers see everything and verify/reject CLAIMED rows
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
        if _is_oric(user):
            return qs
        return qs.filter(employee__user=user)

    def perform_create(self, serializer):
        from apps.people.models import Employee
        serializer.save(employee=Employee.objects.filter(user=self.request.user).first())

    @decorators.action(detail=True, methods=["post"])
    def submit(self, request, pk=None):
        obj = self.get_object()
        if obj.status not in (VerificationStatus.DRAFT, VerificationStatus.REJECTED):
            return response.Response({"detail": "Already claimed/verified."}, status=400)
        obj.status = VerificationStatus.CLAIMED
        obj.rejection_reason = ""
        obj.save(update_fields=["status", "rejection_reason"])
        return response.Response({"detail": "Submitted for verification.", "status": obj.status})

    @decorators.action(detail=True, methods=["post"])
    def verify(self, request, pk=None):
        if not _is_oric(request.user):
            return response.Response({"detail": "ORIC office only."}, status=403)
        obj = self.get_object()
        if obj.status != VerificationStatus.CLAIMED:
            return response.Response({"detail": "Only claimed records can be verified."}, status=400)
        obj.status = VerificationStatus.VERIFIED
        obj.rejection_reason = ""
        obj.save(update_fields=["status", "rejection_reason"])
        return response.Response({"detail": "Verified.", "status": obj.status})

    @decorators.action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        if not _is_oric(request.user):
            return response.Response({"detail": "ORIC office only."}, status=403)
        reason = request.data.get("reason", "").strip()
        if not reason:
            return response.Response({"detail": "Rejection requires a reason."}, status=400)
        obj = self.get_object()
        obj.status = VerificationStatus.REJECTED
        obj.rejection_reason = reason
        obj.save(update_fields=["status", "rejection_reason"])
        return response.Response({"detail": "Rejected.", "status": obj.status})
