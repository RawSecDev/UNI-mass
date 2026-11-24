from django.urls import path

from .views import (
    AttendanceListView,
    AttendancePresentView,
    AttendanceTodayView,
    ClaimStartView,
    ClaimVerifyView,
    MeView,
)

urlpatterns = [
    path("me/", MeView.as_view(), name="me"),
    path("claim/start/", ClaimStartView.as_view(), name="claim_start"),
    path("claim/verify/", ClaimVerifyView.as_view(), name="claim_verify"),
    path("attendance/", AttendanceListView.as_view(), name="attendance_list"),
    path("attendance/today/", AttendanceTodayView.as_view(), name="attendance_today"),
    path("attendance/present/", AttendancePresentView.as_view(), name="attendance_present"),
]
