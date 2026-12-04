from rest_framework.routers import DefaultRouter

from .views import InboxViewSet, WorkflowDefinitionViewSet

router = DefaultRouter()
router.register("inbox", InboxViewSet, basename="inbox")
router.register("definitions", WorkflowDefinitionViewSet, basename="wf-definitions")

urlpatterns = router.urls
