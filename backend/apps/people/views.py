from rest_framework import decorators, response, viewsets

from .models import Employee
from .serializers import EmployeeSerializer


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.select_related("org_unit", "faculty", "user")
    serializer_class = EmployeeSerializer
    search_fields = ("p_no", "full_name", "official_email")
    filterset_fields = ("designation", "appointment_type", "org_unit", "faculty", "is_active")

    def get_serializer_class(self):
        from .serializers import EmployeePublicSerializer
        # Sensitive fields only for the owner or HR/admin — phase in permission classes
        user = self.request.user
        if self.action in ("list", "retrieve") and not user.is_staff:
            return EmployeePublicSerializer
        return EmployeeSerializer

    @decorators.action(detail=False, methods=["get"])
    def me(self, request):
        employee = Employee.objects.filter(user=request.user).first()
        if not employee:
            return response.Response({"detail": "No employee record linked."}, status=404)
        return response.Response(EmployeeSerializer(employee).data)
