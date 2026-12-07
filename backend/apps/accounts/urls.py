from django.urls import path

from .views import (
    AttendanceListView,
    AttendancePresentView,
    AttendanceTodayView,
    ClaimStartView,
    ClaimVerifyView,
    ChangePasswordView,
    MeView,
    RevokeAllSessionsView,
    SessionsView,
)

urlpatterns = [
    path("me/", MeView.as_view(), name="me"),
    path("change-password/", ChangePasswordView.as_view(), name="change_password"),
    path("sessions/", SessionsView.as_view(), name="sessions"),
    path("sessions/revoke-all/", RevokeAllSessionsView.as_view(), name="sessions_revoke_all"),
    path("claim/start/", ClaimStartView.as_view(), name="claim_start"),
    path("claim/verify/", ClaimVerifyView.as_view(), name="claim_verify"),
    path("attendance/", AttendanceListView.as_view(), name="attendance_list"),
    path("attendance/today/", AttendanceTodayView.as_view(), name="attendance_today"),
    path("attendance/present/", AttendancePresentView.as_view(), name="attendance_present"),
]
