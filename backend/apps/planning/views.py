"""Route planning endpoint with explicit provider readiness behavior."""

from django.conf import settings
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import PlanningRequestSerializer


class PlanRoutesView(APIView):
    @extend_schema(
        request=PlanningRequestSerializer,
        responses={
            501: {"type": "object", "properties": {"code": {"type": "string"}}},
            503: {"type": "object", "properties": {"code": {"type": "string"}}},
        },
        operation_id="plan_routes",
        summary="Compare weather conditions for available truck routes",
    )
    def post(self, request):
        serializer = PlanningRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not getattr(settings, "ORS_API_KEY", ""):
            return Response(
                {
                    "code": "routing_provider_unconfigured",
                    "detail": "Route planning is unavailable because no routing provider is configured.",
                },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response(
            {
                "code": "routing_provider_unavailable",
                "detail": "The configured routing provider is not available to this application yet.",
            },
            status=status.HTTP_501_NOT_IMPLEMENTED,
        )
