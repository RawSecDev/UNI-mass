from rest_framework import serializers


class ActivitySerializer(serializers.ModelSerializer):
    """Shared shape for every ORIC activity register."""
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    p_no = serializers.CharField(source="employee.p_no", read_only=True)

    class Meta:
        model = None
        fields = "__all__"
        read_only_fields = ("status", "rejection_reason", "employee")


def build_serializer(model):
    return type(f"{model.__name__}Serializer", (ActivitySerializer,), {"Meta": type("Meta", (), {"model": model, "fields": "__all__", "read_only_fields": ("status", "rejection_reason", "employee")})})
