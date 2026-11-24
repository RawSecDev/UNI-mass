from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import AgendaView, CalendarEventViewSet, EfficiencyView

router = DefaultRouter()
router.register("events", CalendarEventViewSet, basename="calendar-event")

urlpatterns = [
    path("agenda/", AgendaView.as_view(), name="agenda"),
    path("efficiency/", EfficiencyView.as_view(), name="efficiency"),
    path("", include(router.urls)),
]
