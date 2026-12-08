from rest_framework import serializers

from .models import (
    DesignationHistory, Employee, Experience, ProfileChangeRequest,
    Qualification, Training,
)


class EmployeeSerializer(serializers.ModelSerializer):
    length_of_service = serializers.ReadOnlyField()
    designation_display = serializers.CharField(source="get_designation_display", read_only=True)
    org_unit_name = serializers.CharField(source="org_unit.name", read_only=True)
    faculty_name = serializers.CharField(source="faculty.name", read_only=True)

    class Meta:
        model = Employee
        fields = "__all__"


class EmployeePublicSerializer(EmployeeSerializer):
    """Self/normal view — sensitive fields masked unless HR/self."""
    class Meta(EmployeeSerializer.Meta):
        fields = (
            "id", "p_no", "full_name", "designation", "designation_display", "appointment_type",
            "bps_grade", "org_unit", "org_unit_name", "faculty", "faculty_name",
            "date_of_joining", "retirement_or_contract_expiry", "official_email",
            "photo", "source", "is_active", "length_of_service",
            "created_at", "updated_at",
        )


class QualificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Qualification
        fields = "__all__"
        read_only_fields = ("status", "verified_by", "verified_at", "verified_payload_hash", "supersedes", "superseded_by")

    def validate_degree_type(self, value):
        if not value:
            return value
        from apps.core.models import Term
        if not Term.objects.filter(vocabulary__code="degree_type", code=value, active=True).exists():
            raise serializers.ValidationError("Unknown degree_type vocabulary term.")
        return value


class ExperienceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Experience
        fields = "__all__"


class DesignationHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = DesignationHistory
        fields = "__all__"


class TrainingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Training
        fields = "__all__"


class SelfEditSerializer(serializers.ModelSerializer):
    """Fields an employee may edit on their own record — everything else
    routes through ProfileChangeRequest → HR."""
    class Meta:
        model = Employee
        fields = (
            "personal_email", "cell", "postal_address",
            "gender", "father_name", "domicile", "nationality", "marital_status",
            "orcid", "google_scholar_id", "scopus_id", "wos_researcher_id",
        )


class ProfileChangeRequestSerializer(serializers.ModelSerializer):
    decided_by_name = serializers.CharField(source="decided_by.get_full_name", read_only=True)
    employee_name = serializers.CharField(source="employee.full_name", read_only=True)
    employee_p_no = serializers.CharField(source="employee.p_no", read_only=True)

    class Meta:
        model = ProfileChangeRequest
        fields = "__all__"
        read_only_fields = ("approved", "decided_by", "decided_at", "old_value", "employee")
