from rest_framework import permissions, viewsets

from .models import (
    AcademicProgram, AssessmentCriterionResult, AuthorityAssignment, Campus,
    CorrectiveAction, Course, Faculty, OrgUnit, Post, ProgramEnrollment,
    ProgramLearningOutcome, ProgramSelfAssessment, TtsEligibilityRule,
)
from .serializers import (
    AcademicProgramSerializer, AssessmentCriterionResultSerializer,
    AuthorityAssignmentSerializer, CampusSerializer, CorrectiveActionSerializer,
    CourseSerializer, FacultySerializer, OrgUnitSerializer, PostSerializer,
    ProgramEnrollmentSerializer, ProgramLearningOutcomeSerializer,
    ProgramSelfAssessmentSerializer, TtsEligibilityRuleSerializer,
)


class OrgConfigPermission(permissions.IsAuthenticated):
    """Read org configuration as an authenticated tenant user; writes are
    university configuration work, not faculty self-service."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_staff or request.user.roles.filter(
            role__in=("ADMIN", "REGISTRAR")).exists()


class CampusViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = Campus.objects.all()
    serializer_class = CampusSerializer
    search_fields = ("name", "code")


class FacultyViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = Faculty.objects.select_related("campus").order_by("name")
    serializer_class = FacultySerializer
    search_fields = ("name", "code")


class OrgUnitViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = OrgUnit.objects.select_related("faculty", "parent").order_by("faculty__name", "parent__name", "name")
    serializer_class = OrgUnitSerializer
    search_fields = ("name", "code")
    filterset_fields = ("kind", "faculty", "is_constituent")


class PostViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = Post.objects.select_related("org_unit")
    serializer_class = PostSerializer
    filterset_fields = ("kind", "org_unit")


class AuthorityAssignmentViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = AuthorityAssignment.objects.select_related("user", "post", "post__org_unit")
    serializer_class = AuthorityAssignmentSerializer
    filterset_fields = ("post", "user")


class AcademicProgramViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = AcademicProgram.objects.select_related("org_unit")
    serializer_class = AcademicProgramSerializer
    search_fields = ("name", "code")
    filterset_fields = ("org_unit", "level", "is_active")


class CourseViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = Course.objects.select_related("program")
    serializer_class = CourseSerializer
    search_fields = ("title", "code")
    filterset_fields = ("program", "level", "is_active")


class ProgramLearningOutcomeViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = ProgramLearningOutcome.objects.select_related("program")
    serializer_class = ProgramLearningOutcomeSerializer
    filterset_fields = ("program", "version", "is_active")


class ProgramEnrollmentViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = ProgramEnrollment.objects.select_related("program")
    serializer_class = ProgramEnrollmentSerializer
    filterset_fields = ("program", "year", "term")


class ProgramSelfAssessmentViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = ProgramSelfAssessment.objects.select_related("program")
    serializer_class = ProgramSelfAssessmentSerializer
    filterset_fields = ("program", "status")


class AssessmentCriterionResultViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = AssessmentCriterionResult.objects.select_related("assessment")
    serializer_class = AssessmentCriterionResultSerializer
    filterset_fields = ("assessment", "standard_number", "rating")


class CorrectiveActionViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = CorrectiveAction.objects.select_related("assessment", "criterion")
    serializer_class = CorrectiveActionSerializer
    filterset_fields = ("assessment", "status")


class TtsEligibilityRuleViewSet(viewsets.ModelViewSet):
    permission_classes = [OrgConfigPermission]
    queryset = TtsEligibilityRule.objects.all()
    serializer_class = TtsEligibilityRuleSerializer
    filterset_fields = ("designation", "discipline", "version", "active")
