"""API and operational endpoint routing."""

from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from rest_framework.routers import DefaultRouter

from apps.planning.views import PlanRoutesView, SearchView

from .views import api_index, health_check

router = DefaultRouter()

urlpatterns = [
    path("", api_index, name="api-index"),
    path("api/places/", SearchView.as_view(), name="places"),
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
