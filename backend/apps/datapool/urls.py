from django.urls import path

from .views import DatasetListView, ImportBatchActionView, ImportBatchView, QualityReadinessView, ReportRunDownloadView, ReportRunListView, ReportTemplateListView

urlpatterns = [
    path("templates/", ReportTemplateListView.as_view(), name="report-templates"),
    path("quality/", QualityReadinessView.as_view(), name="datapool-quality"),
    path("datasets/", DatasetListView.as_view(), name="datapool-datasets"),
    path("imports/", ImportBatchView.as_view(), name="import-batches"),
    path("imports/<uuid:pk>/<str:action>/", ImportBatchActionView.as_view(), name="import-batch-action"),
    path("runs/", ReportRunListView.as_view(), name="report-runs"),
    path("runs/<uuid:pk>/download/", ReportRunDownloadView.as_view(), name="report-run-download"),
]
