from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from apps.accounts.views import LogoutView, ThrottledTokenObtainPairView, ThrottledTokenRefreshView


def health(request):
    return JsonResponse({"status": "ok", "service": "uni-mass-api"})


urlpatterns = [
    path("", health),
    path("health/", health, name="health"),
    # Django admin lives only under /sysadmin so it never collides with the
    # application's own /admin frontend route or duplicate admin namespaces.
    path("sysadmin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="docs"),
    path("api/v1/auth/token/", ThrottledTokenObtainPairView.as_view(), name="token_obtain"),
    path("api/v1/auth/token/refresh/", ThrottledTokenRefreshView.as_view(), name="token_refresh"),
    path("api/v1/auth/logout/", LogoutView.as_view(), name="logout"),
    path("api/v1/accounts/", include("apps.accounts.urls")),
    path("api/v1/org/", include("apps.org.urls")),
    path("api/v1/people/", include("apps.people.urls")),
    path("api/v1/workflow/", include("apps.workflow.urls")),
    path("api/v1/sar/", include("apps.sar.urls")),
    path("api/v1/oric/", include("apps.oric.urls")),
    path("api/v1/evidence/", include("apps.evidence.urls")),
    path("api/v1/notifications/", include("apps.notifications.urls")),
    path("api/v1/workspace/", include("apps.workspace.urls")),
    path("api/v1/datapool/", include("apps.datapool.urls")),
    path("api/v1/", include("apps.core.urls")),
]
