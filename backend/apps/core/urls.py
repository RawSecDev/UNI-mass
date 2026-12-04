from django.urls import path

from .platform_views import TenantDetailView, TenantListCreateView
from .views import DashboardView

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("platform/tenants/", TenantListCreateView.as_view(), name="tenant-list"),
    path("platform/tenants/<uuid:pk>/", TenantDetailView.as_view(), name="tenant-detail"),
]
