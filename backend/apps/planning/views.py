from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from .providers.geocoding import places
from .serializers import LocationInputSerializer, PlanningRequestSerializer
from .service import plan_trip


class SearchView(APIView):
    @extend_schema(
        parameters=[OpenApiParameter("q", str, required=True)],
        responses=LocationInputSerializer(many=True),
    )
    def get(self, request):
        query = serializers.CharField(min_length=3, max_length=150).run_validation(
            request.query_params.get("q")
        )
        return Response(places(query))


class PlanRoutesView(APIView):
    @extend_schema(
        request=PlanningRequestSerializer,
        responses={200: dict, 422: dict, 502: dict, 503: dict},
        operation_id="plan_routes",
        summary="Compare truck routes at departure and 48 hourly offsets",
    )
    def post(self, request):
        serializer = PlanningRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(plan_trip(serializer.validated_data))
