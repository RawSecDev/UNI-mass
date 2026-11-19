from rest_framework import serializers

from .models import (
    DesignationHistory, Employee, Experience, Qualification, Training,
)


class EmployeeSerializer(serializers.ModelSerializer):
    length_of_service = serializers.ReadOnlyField()
    org_unit_name = serializers.CharField(source="org_unit.name", read_only=True)
    faculty_name = serializers.CharField(source="faculty.name", read_only=True)

    class Meta:
        model = Employee
        fields = "__all__"


class EmployeePublicSerializer(EmployeeSerializer):
    """Self/normal view — sensitive fields masked unless HR/self."""
    class Meta(EmployeeSerializer.Meta):
        exclude = ("cnic", "ntn", "bank_name", "bank_branch", "bank_account")


class QualificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Qualification
        fields = "__all__"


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
