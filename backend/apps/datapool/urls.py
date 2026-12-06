from django.urls import path

from .views import QualityReadinessView, ReportRunDownloadView, ReportRunListView, ReportTemplateListView

urlpatterns = [
    path("templates/", ReportTemplateListView.as_view(), name="report-templates"),
    path("quality/", QualityReadinessView.as_view(), name="datapool-quality"),
    path("runs/", ReportRunListView.as_view(), name="report-runs"),
    path("runs/<uuid:pk>/download/", ReportRunDownloadView.as_view(), name="report-run-download"),
]
