from rest_framework.routers import DefaultRouter

from .views import EvidenceFileViewSet

router = DefaultRouter()
router.register("files", EvidenceFileViewSet, basename="evidence-files")

urlpatterns = router.urls
