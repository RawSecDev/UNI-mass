from rest_framework.routers import DefaultRouter

from .views import ChangeRequestViewSet, EmployeeViewSet

router = DefaultRouter()
router.register("employees", EmployeeViewSet)
router.register("change-requests", ChangeRequestViewSet, basename="change-requests")

urlpatterns = router.urls
