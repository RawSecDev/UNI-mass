from rest_framework import serializers

from .models import (
    AcademicProgram, AssessmentCriterionResult, AuthorityAssignment, Campus,
    CorrectiveAction, Course, Faculty, OrgUnit, Post, ProgramEnrollment,
    ProgramLearningOutcome, ProgramSelfAssessment, TtsEligibilityRule,
)


class CampusSerializer(serializers.ModelSerializer):
    class Meta:
        model = Campus
        fields = "__all__"


class FacultySerializer(serializers.ModelSerializer):
    campus_name = serializers.CharField(source="campus.name", read_only=True)

    class Meta:
        model = Faculty
        fields = "__all__"


class OrgUnitSerializer(serializers.ModelSerializer):
    faculty_name = serializers.CharField(source="faculty.name", read_only=True)
    parent_name = serializers.CharField(source="parent.name", read_only=True)
    kind_display = serializers.CharField(source="get_kind_display", read_only=True)

    class Meta:
        model = OrgUnit
        fields = "__all__"


class PostSerializer(serializers.ModelSerializer):
    org_unit_name = serializers.CharField(source="org_unit.name", read_only=True)

    class Meta:
        model = Post
        fields = "__all__"


class AuthorityAssignmentSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source="user.get_full_name", read_only=True)
    post_title = serializers.CharField(source="post.title", read_only=True)

    class Meta:
        model = AuthorityAssignment
        fields = "__all__"


class AcademicProgramSerializer(serializers.ModelSerializer):
    org_unit_name = serializers.CharField(source="org_unit.name", read_only=True)
    class Meta:
        model = AcademicProgram
        fields = "__all__"


class CourseSerializer(serializers.ModelSerializer):
    program_name = serializers.CharField(source="program.name", read_only=True)
    class Meta:
        model = Course
        fields = "__all__"


class ProgramLearningOutcomeSerializer(serializers.ModelSerializer):
    program_name = serializers.CharField(source="program.name", read_only=True)
    class Meta:
        model = ProgramLearningOutcome
        fields = "__all__"


class ProgramEnrollmentSerializer(serializers.ModelSerializer):
    program_name = serializers.CharField(source="program.name", read_only=True)
    class Meta:
        model = ProgramEnrollment
        fields = "__all__"


class ProgramSelfAssessmentSerializer(serializers.ModelSerializer):
    program_name = serializers.CharField(source="program.name", read_only=True)
    class Meta:
        model = ProgramSelfAssessment
        fields = "__all__"


class AssessmentCriterionResultSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssessmentCriterionResult
        fields = "__all__"


class CorrectiveActionSerializer(serializers.ModelSerializer):
    class Meta:
        model = CorrectiveAction
        fields = "__all__"


class TtsEligibilityRuleSerializer(serializers.ModelSerializer):
    class Meta:
        model = TtsEligibilityRule
        fields = "__all__"
