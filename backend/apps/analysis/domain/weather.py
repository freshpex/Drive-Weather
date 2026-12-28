"""Provider-independent weather values and Open-Meteo normalization."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from typing import Any

_KM_PER_MILE = Decimal("1.609344")
_MM_PER_INCH = Decimal("25.4")
_CM_PER_INCH = Decimal("2.54")


@dataclass(frozen=True)
class WeatherSample:
    forecast_at: datetime
    wind_mph: Decimal | None
    rain_in_per_hour: Decimal | None
    snow_in_per_hour: Decimal | None
    partial_rain: bool = False


class WeatherPayloadError(ValueError):
    """Raised when a weather provider response cannot be normalized."""


def _optional_nonnegative_decimal(value: Any, field: str) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise WeatherPayloadError(f"{field} must be a non-negative number or null")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise WeatherPayloadError(
            f"{field} must be a non-negative number or null"
        ) from None
    if not number.is_finite() or number < 0:
        raise WeatherPayloadError(f"{field} must be a non-negative finite number")
    return number


def kmh_to_mph(value: Any) -> Decimal | None:
    speed = _optional_nonnegative_decimal(value, "wind speed")
    return speed / _KM_PER_MILE if speed is not None else None


def mm_per_hour_to_inches_per_hour(value: Any) -> Decimal | None:
    rate = _optional_nonnegative_decimal(value, "rainfall")
    return rate / _MM_PER_INCH if rate is not None else None


def cm_per_hour_to_inches_per_hour(value: Any) -> Decimal | None:
    rate = _optional_nonnegative_decimal(value, "snowfall")
    return rate / _CM_PER_INCH if rate is not None else None


def _forecast_time(value: Any) -> datetime:
    if not isinstance(value, str):
        raise WeatherPayloadError("forecast time must be an ISO 8601 string")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise WeatherPayloadError(
            "forecast time must be a valid ISO 8601 value"
        ) from None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _array(hourly: Mapping[str, Any], name: str, count: int) -> list[Any]:
    values = hourly.get(name)
    if values is None:
        return [None] * count
    if not isinstance(values, list) or len(values) != count:
        raise WeatherPayloadError(
            f"hourly field {name} must match the time array length"
        )
    return values


def normalize_open_meteo_hourly(
    payload: Mapping[str, Any],
) -> tuple[WeatherSample, ...]:
    """Normalize Open-Meteo hourly arrays requested in km/h, mm, and cm.

    Rain and showers are summed as liquid precipitation for the same hourly
    interval. If one is missing, the other remains usable; if both are absent,
    rainfall is unknown. Open-Meteo hourly accumulations are numerically an
    hourly rate when expressed per one-hour forecast interval.
    """
    hourly = payload.get("hourly")
    if not isinstance(hourly, Mapping):
        raise WeatherPayloadError("response is missing the hourly forecast object")
    times = hourly.get("time")
    if not isinstance(times, list):
        raise WeatherPayloadError("hourly time must be an array")

    winds = _array(hourly, "wind_speed_10m", len(times))
    rains = _array(hourly, "rain", len(times))
    showers = _array(hourly, "showers", len(times))
    snows = _array(hourly, "snowfall", len(times))
    samples = []
    for index, time_value in enumerate(times):
        rain = _optional_nonnegative_decimal(rains[index], "rain")
        shower = _optional_nonnegative_decimal(showers[index], "showers")
        liquid_mm = (rain or Decimal(0)) + (shower or Decimal(0))
        has_rain_data = rain is not None or shower is not None
        samples.append(
            WeatherSample(
                forecast_at=_forecast_time(time_value),
                partial_rain=rain is None or shower is None,
                wind_mph=kmh_to_mph(winds[index]),
                rain_in_per_hour=(
                    mm_per_hour_to_inches_per_hour(liquid_mm) if has_rain_data else None
                ),
                snow_in_per_hour=cm_per_hour_to_inches_per_hour(snows[index]),
            )
        )
    return tuple(samples)
