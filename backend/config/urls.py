"""API and operational endpoint routing."""

from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from .views import health_check
from apps.planning.views import PlanRoutesView

router = DefaultRouter()

urlpatterns = [
    path("api/health/", health_check, name="health"),
    path("api/routes/plan/", PlanRoutesView.as_view(), name="route-plan"),
    path("api/schema/", SpectacularAPIView.as_view(), name="api-schema"),
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="api-schema"),
        name="api-docs",
    ),
    path("api/", include(router.urls)),
]
