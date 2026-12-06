from rest_framework.routers import DefaultRouter

from django.urls import path

from .views import ChangeRequestViewSet, EmployeeViewSet, ProfileRecordLifecycleView

router = DefaultRouter()
router.register("employees", EmployeeViewSet)
router.register("change-requests", ChangeRequestViewSet, basename="change-requests")

urlpatterns = router.urls + [
    path("profile-records/<str:kind>/<uuid:pk>/", ProfileRecordLifecycleView.as_view(), name="profile-record-lifecycle"),
]
