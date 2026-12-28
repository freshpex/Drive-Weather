"""Weather risk classification and truck-load overrides."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from enum import IntEnum
from typing import Mapping


class RiskLevel(IntEnum):
    LOW = 0
    MODERATE = 1
    HIGH = 2
    SEVERE = 3
    NO_TRAVEL = 4


@dataclass(frozen=True)
class WeatherRisk:
    level: RiskLevel | None
    missing: tuple[str, ...]
    measurements: tuple[tuple[str, Decimal | None], ...]


_KG_PER_LB = Decimal("0.45359237")
_LOAD_30K_KG = Decimal("30000") * _KG_PER_LB
_LOAD_40K_KG = Decimal("40000") * _KG_PER_LB


def pounds_to_kilograms(pounds: Decimal | int | str) -> Decimal:
    value = _nonnegative_decimal(pounds, "load weight")
    return value * _KG_PER_LB


def _nonnegative_decimal(value: Decimal | int | float | str, name: str) -> Decimal:
    if isinstance(value, bool):
        raise ValueError(f"{name} must be a non-negative number")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ValueError(f"{name} must be a non-negative number") from None
    if not number.is_finite() or number < 0:
        raise ValueError(f"{name} must be a non-negative finite number")
    return number


def _wind_level(mph: Decimal, load_kg: Decimal) -> RiskLevel:
    if mph >= 55:
        return RiskLevel.NO_TRAVEL
    if mph >= 45:
        if load_kg > _LOAD_30K_KG:
            return RiskLevel.NO_TRAVEL
        return RiskLevel.SEVERE
    if mph >= 35:
        if load_kg > _LOAD_40K_KG:
            return RiskLevel.SEVERE
        return RiskLevel.HIGH
    if mph >= 25:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def _rain_level(inches_per_hour: Decimal) -> RiskLevel:
    if inches_per_hour > Decimal("1.00"):
        return RiskLevel.NO_TRAVEL
    if inches_per_hour >= Decimal("0.50"):
        return RiskLevel.SEVERE
    if inches_per_hour >= Decimal("0.25"):
        return RiskLevel.HIGH
    if inches_per_hour >= Decimal("0.10"):
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def _snow_level(inches_per_hour: Decimal) -> RiskLevel:
    if inches_per_hour > Decimal("3.0"):
        return RiskLevel.NO_TRAVEL
    if inches_per_hour >= Decimal("2.0"):
        return RiskLevel.SEVERE
    if inches_per_hour >= Decimal("1.0"):
        return RiskLevel.HIGH
    if inches_per_hour >= Decimal("0.5"):
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def assess_weather_risk(
    *,
    wind_mph: Decimal | int | float | str | None,
    rain_in_per_hour: Decimal | int | float | str | None,
    snow_in_per_hour: Decimal | int | float | str | None,
    load_kg: Decimal | int | float | str,
) -> WeatherRisk:
    """Return the most serious available condition; missing data is never low risk."""
    truck_load = _nonnegative_decimal(load_kg, "load weight")
    raw: Mapping[str, Decimal | int | float | str | None] = {
        "wind": wind_mph,
        "rain": rain_in_per_hour,
        "snow": snow_in_per_hour,
    }
    parsed: dict[str, Decimal | None] = {}
    for name, value in raw.items():
        parsed[name] = None if value is None else _nonnegative_decimal(value, name)

    levels: list[RiskLevel] = []
    if parsed["wind"] is not None:
        levels.append(_wind_level(parsed["wind"], truck_load))
    if parsed["rain"] is not None:
        levels.append(_rain_level(parsed["rain"]))
    if parsed["snow"] is not None:
        levels.append(_snow_level(parsed["snow"]))

    return WeatherRisk(
        level=max(levels) if levels else None,
        missing=tuple(name for name, value in parsed.items() if value is None),
        measurements=tuple(parsed.items()),
    )
