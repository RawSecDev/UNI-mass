from django.utils import timezone
from rest_framework import decorators, response, viewsets

from .models import Notification
from .serializers import NotificationSerializer


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = NotificationSerializer

    def get_queryset(self):
        return self.request.user.notifications.order_by("-created_at")

    @decorators.action(detail=False, methods=["get"])
    def unread(self, request):
        return response.Response({"count": self.get_queryset().filter(read_at__isnull=True).count()})

    @decorators.action(detail=True, methods=["post"])
    def read(self, request, pk=None):
        n = self.get_object()
        n.read_at = timezone.now()
        n.save(update_fields=["read_at"])
        return response.Response({"detail": "Read."})

    @decorators.action(detail=False, methods=["post"])
    def read_all(self, request):
        self.get_queryset().filter(read_at__isnull=True).update(read_at=timezone.now())
        return response.Response({"detail": "All read."})
