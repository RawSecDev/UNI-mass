from rest_framework.routers import DefaultRouter

from .views import CycleViewSet, SARViewSet, TemplateViewSet

router = DefaultRouter()
router.register("cycles", CycleViewSet)
router.register("sars", SARViewSet, basename="sar")
router.register("templates", TemplateViewSet, basename="template")

urlpatterns = router.urls
