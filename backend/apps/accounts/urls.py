from django.urls import path

from .views import ClaimStartView, ClaimVerifyView, MeView

urlpatterns = [
    path("me/", MeView.as_view(), name="me"),
    path("claim/start/", ClaimStartView.as_view(), name="claim_start"),
    path("claim/verify/", ClaimVerifyView.as_view(), name="claim_verify"),
]
