"""Validated, unit-explicit inputs for route planning."""

from decimal import Decimal

from django.utils.dateparse import parse_datetime
from django.utils.timezone import is_aware
from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from rest_framework.fields import DateTimeField


class OffsetDateTimeField(DateTimeField):
    """Require clients to make the intended global departure instant explicit."""

    def to_internal_value(self, value):
        if isinstance(value, str):
            try:
                parsed = parse_datetime(value)
            except ValueError:
                parsed = None
            if parsed is None or not is_aware(parsed):
                raise ValidationError(
                    "Include a UTC offset or timezone in departure_at."
                )
        result = super().to_internal_value(value)
        if not is_aware(result):
            raise ValidationError("Include a UTC offset or timezone in departure_at.")
        return result


class LocationInputSerializer(serializers.Serializer):
    label = serializers.CharField(max_length=200, trim_whitespace=True)
    latitude = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal(-90), max_value=Decimal(90)
    )
    longitude = serializers.DecimalField(
        max_digits=9,
        decimal_places=6,
        min_value=Decimal(-180),
        max_value=Decimal(180),
    )
    country_code = serializers.CharField(max_length=2, required=False, allow_blank=True)


class PlanningRequestSerializer(serializers.Serializer):
    origin = LocationInputSerializer()
    destination = LocationInputSerializer()
    departure_at = OffsetDateTimeField()
    load_weight = serializers.DecimalField(
        max_digits=9,
        decimal_places=2,
        min_value=Decimal(0),
        max_value=Decimal(200000),
    )
    load_unit = serializers.ChoiceField(choices=("lb", "kg"))
    checkpoint_interval = serializers.ChoiceField(choices=(10, 25, 50))
    distance_unit = serializers.ChoiceField(choices=("mi", "km"))

    def validate(self, attrs):
        origin = attrs["origin"]
        destination = attrs["destination"]
        if (
            origin["latitude"] == destination["latitude"]
            and origin["longitude"] == destination["longitude"]
        ):
            raise ValidationError(
                {"destination": "Choose a destination different from the origin."}
            )
        return attrs
