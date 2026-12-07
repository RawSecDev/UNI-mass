from django.urls import path

from .platform_views import (
    QuoteDetailView, QuoteListView, QuoteSubmitView,
    PlatformEmployeeCvView, PlatformHesExportView, PlatformReportGenerateView,
    PlatformReportSarsView, PlatformReportSchedulesView, PlatformReportTemplatesView,
    PlatformTenantWorkbookView, PlatformTtsDossierView,
    PlatformSarDetailView, PlatformStaffDetailView, PlatformStaffView,
    TenantDetailView, TenantImpersonateView, TenantInspectView, TenantListCreateView,
)
from .views import DashboardView, EmailTemplateSettingsView, TenantAdminSettingsView, TenantWorkbookView

urlpatterns = [
    path("dashboard/", DashboardView.as_view(), name="dashboard"),
    path("settings/tenant/", TenantAdminSettingsView.as_view(), name="tenant-admin-settings"),
    path("settings/email-templates/", EmailTemplateSettingsView.as_view(), name="email-template-settings"),
    path("settings/email-templates/<uuid:pk>/", EmailTemplateSettingsView.as_view(), name="email-template-detail"),
    path("reports/tenant/<str:report>/", TenantWorkbookView.as_view(), name="tenant-report-workbook"),
    path("platform/tenants/", TenantListCreateView.as_view(), name="tenant-list"),
    path("platform/tenants/<uuid:pk>/", TenantDetailView.as_view(), name="tenant-detail"),
    path("platform/tenants/<uuid:pk>/inspect/", TenantInspectView.as_view(), name="tenant-inspect"),
    path("platform/tenants/<uuid:pk>/impersonate/", TenantImpersonateView.as_view(), name="tenant-impersonate"),
    path("platform/quotes/", QuoteListView.as_view(), name="quote-list"),
    path("platform/quotes/<uuid:pk>/", QuoteDetailView.as_view(), name="quote-detail"),
    path("quote/", QuoteSubmitView.as_view(), name="quote-submit"),
    path("platform/staff/", PlatformStaffView.as_view(), name="platform-staff"),
    path("platform/staff/<uuid:pk>/", PlatformStaffDetailView.as_view(), name="platform-staff-detail"),
    path("platform/reports/templates/", PlatformReportTemplatesView.as_view(), name="platform-report-templates"),
    path("platform/reports/generate/", PlatformReportGenerateView.as_view(), name="platform-report-generate"),
    path("platform/reports/schedules/", PlatformReportSchedulesView.as_view(), name="platform-report-schedules"),
    path("platform/reports/hes/", PlatformHesExportView.as_view(), name="platform-report-hes"),
    path("platform/reports/cv/<uuid:employee_id>/", PlatformEmployeeCvView.as_view(), name="platform-report-cv"),
    path("platform/reports/tenant/<str:report>/", PlatformTenantWorkbookView.as_view(), name="platform-report-workbook"),
    path("platform/reports/tts/<uuid:employee_id>/", PlatformTtsDossierView.as_view(), name="platform-report-tts"),
    path("platform/reports/sars/", PlatformReportSarsView.as_view(), name="platform-report-sars"),
    path("platform/reports/sars/<uuid:pk>/", PlatformSarDetailView.as_view(), name="platform-sar-detail"),
]
