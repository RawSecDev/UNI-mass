from rest_framework.routers import DefaultRouter

from .views import (
    AcademicProgramViewSet, AssessmentCriterionResultViewSet, AuthorityAssignmentViewSet,
    CampusViewSet, CorrectiveActionViewSet, CourseViewSet, FacultyViewSet, OrgUnitViewSet,
    PostViewSet, ProgramEnrollmentViewSet, ProgramLearningOutcomeViewSet,
    ProgramSelfAssessmentViewSet, TtsEligibilityRuleViewSet,
)

router = DefaultRouter()
router.register("campuses", CampusViewSet)
router.register("faculties", FacultyViewSet)
router.register("units", OrgUnitViewSet)
router.register("posts", PostViewSet)
router.register("assignments", AuthorityAssignmentViewSet)
router.register("programs", AcademicProgramViewSet)
router.register("courses", CourseViewSet)
router.register("plos", ProgramLearningOutcomeViewSet)
router.register("enrollments", ProgramEnrollmentViewSet)
router.register("self-assessments", ProgramSelfAssessmentViewSet)
router.register("assessment-criteria", AssessmentCriterionResultViewSet)
router.register("corrective-actions", CorrectiveActionViewSet)
router.register("tts-rules", TtsEligibilityRuleViewSet)

urlpatterns = router.urls
