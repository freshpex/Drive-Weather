"""Route segment accounting and lexicographical safety recommendations."""

from __future__ import annotations

import itertools
from collections.abc import Sequence
from dataclasses import dataclass
from math import isfinite

from .risk import RiskLevel

METERS_PER_MILE = 1609.344


@dataclass(frozen=True)
class CheckpointRisk:
    distance_m: float
    level: RiskLevel | None


@dataclass(frozen=True)
class NoTravelSegment:
    start_distance_m: float
    end_distance_m: float

    @property
    def distance_m(self) -> float:
        return self.end_distance_m - self.start_distance_m


@dataclass(frozen=True)
class RouteMetrics:
    route_id: str
    total_distance_m: float
    travel_time_seconds: float
    severe_miles: float
    high_miles: float
    moderate_miles: float
    low_miles: float
    no_travel_miles: float
    unknown_miles: float
    average_risk: float | None
    affected_checkpoints: int
    no_travel_segments: tuple[NoTravelSegment, ...]
    blocked: bool
    incomplete: bool


@dataclass(frozen=True)
class RouteRecommendation:
    route_id: str | None
    explanation: str


def evaluate_route(
    route_id: str,
    total_distance_m: float,
    travel_time_seconds: float,
    checkpoints: Sequence[CheckpointRisk],
) -> RouteMetrics:
    """Attribute each interval to its upstream checkpoint, [start, next)."""
    if not route_id:
        raise ValueError("route id is required")
    if not isfinite(total_distance_m) or total_distance_m <= 0:
        raise ValueError("route distance must be a positive finite number")
    if not isfinite(travel_time_seconds) or travel_time_seconds < 0:
        raise ValueError("travel time must be a non-negative finite number")
    if len(checkpoints) < 2:
        raise ValueError("at least an origin and destination checkpoint are required")
    if abs(checkpoints[0].distance_m) > 1e-6:
        raise ValueError("first checkpoint must be at the route origin")
    if abs(checkpoints[-1].distance_m - total_distance_m) > 1e-6:
        raise ValueError("last checkpoint must be at the route destination")

    previous_distance = -1.0
    for checkpoint in checkpoints:
        if not isfinite(checkpoint.distance_m):
            raise ValueError("checkpoint distance must be finite")
        if checkpoint.distance_m <= previous_distance:
            raise ValueError("checkpoint distances must be strictly increasing")
        if checkpoint.distance_m < 0 or checkpoint.distance_m > total_distance_m:
            raise ValueError("checkpoint distance must be within the route")
        previous_distance = checkpoint.distance_m

    miles_by_level = {
        RiskLevel.LOW: 0.0,
        RiskLevel.MODERATE: 0.0,
        RiskLevel.HIGH: 0.0,
        RiskLevel.SEVERE: 0.0,
    }
    no_travel_segments: list[NoTravelSegment] = []
    unknown_miles = 0.0
    weighted_risk = 0.0
    known_miles = 0.0

    for start, end in itertools.pairwise(checkpoints):
        segment_miles = (end.distance_m - start.distance_m) / METERS_PER_MILE
        if start.level is None:
            unknown_miles += segment_miles
        elif start.level == RiskLevel.NO_TRAVEL:
            no_travel_segments.append(NoTravelSegment(start.distance_m, end.distance_m))
        else:
            miles_by_level[start.level] += segment_miles
            weighted_risk += int(start.level) * segment_miles
            known_miles += segment_miles

    affected = sum(
        1
        for checkpoint in checkpoints
        if checkpoint.level is not None and checkpoint.level >= RiskLevel.MODERATE
    )
    has_no_travel_checkpoint = any(
        checkpoint.level == RiskLevel.NO_TRAVEL for checkpoint in checkpoints
    )

    return RouteMetrics(
        route_id=route_id,
        total_distance_m=total_distance_m,
        travel_time_seconds=travel_time_seconds,
        severe_miles=miles_by_level[RiskLevel.SEVERE],
        high_miles=miles_by_level[RiskLevel.HIGH],
        moderate_miles=miles_by_level[RiskLevel.MODERATE],
        low_miles=miles_by_level[RiskLevel.LOW],
        no_travel_miles=sum(segment.distance_m for segment in no_travel_segments)
        / METERS_PER_MILE,
        unknown_miles=unknown_miles,
        average_risk=weighted_risk / known_miles if known_miles else None,
        affected_checkpoints=affected,
        no_travel_segments=tuple(no_travel_segments),
        blocked=has_no_travel_checkpoint,
        incomplete=any(c.level is None for c in checkpoints),
    )


def rank_key(route: RouteMetrics) -> tuple[float, float, float, float]:
    return (
        route.severe_miles,
        route.high_miles,
        route.average_risk if route.average_risk is not None else float("inf"),
        route.travel_time_seconds,
    )


def recommend_route(routes: Sequence[RouteMetrics]) -> RouteRecommendation:
    """Choose a safe route by the mandated lexicographical metric priority."""
    if not routes:
        return RouteRecommendation(
            None, "No route options were returned by the provider."
        )

    safe_routes = [route for route in routes if not route.blocked]
    if not safe_routes:
        return RouteRecommendation(
            None,
            "No safe option was identified because every available route contains a No Travel checkpoint.",
        )

    eligible = [route for route in safe_routes if not route.incomplete]
    if not eligible:
        return RouteRecommendation(
            None,
            "Forecast unavailable at one or more checkpoints on every unblocked route. No recommendation.",
        )
    selected = min(eligible, key=rank_key)
    average_risk = (
        f"{selected.average_risk:.2f} over known forecast miles"
        if selected.average_risk is not None
        else "unavailable"
    )
    explanation = (
        f"Selected {selected.route_id}: {selected.severe_miles:.1f} severe-risk mi, "
        f"{selected.high_miles:.1f} high-risk mi, "
        f"average risk {average_risk}, "
        f"and {selected.travel_time_seconds / 60:.0f} min."
    )
    return RouteRecommendation(selected.route_id, explanation)
