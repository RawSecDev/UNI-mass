from django.urls import path

from .platform_views import (
    QuoteDetailView, QuoteListView, QuoteSubmitView,
    TenantDetailView, TenantImpersonateView, TenantInspectView, TenantListCreateView,
)
from .views import DashboardView

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("platform/tenants/", TenantListCreateView.as_view(), name="tenant-list"),
    path("platform/tenants/<uuid:pk>/", TenantDetailView.as_view(), name="tenant-detail"),
    path("platform/tenants/<uuid:pk>/inspect/", TenantInspectView.as_view(), name="tenant-inspect"),
    path("platform/tenants/<uuid:pk>/impersonate/", TenantImpersonateView.as_view(), name="tenant-impersonate"),
    path("platform/quotes/", QuoteListView.as_view(), name="quote-list"),
    path("platform/quotes/<uuid:pk>/", QuoteDetailView.as_view(), name="quote-detail"),
    path("quote/", QuoteSubmitView.as_view(), name="quote-submit"),
]
