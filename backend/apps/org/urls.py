from rest_framework.routers import DefaultRouter

from .views import (
    AuthorityAssignmentViewSet, CampusViewSet, FacultyViewSet, OrgUnitViewSet, PostViewSet,
)

router = DefaultRouter()
router.register("campuses", CampusViewSet)
router.register("faculties", FacultyViewSet)
router.register("units", OrgUnitViewSet)
router.register("posts", PostViewSet)
router.register("assignments", AuthorityAssignmentViewSet)

urlpatterns = router.urls
