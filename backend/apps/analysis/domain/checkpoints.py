"""Distance-based route checkpoint generation and ETA interpolation."""

from __future__ import annotations

import itertools
from bisect import bisect_left
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from math import asin, atan2, cos, degrees, isfinite, radians, sin, sqrt

EARTH_RADIUS_M = 6_371_008.8


@dataclass(frozen=True)
class RouteCoordinate:
    latitude: float
    longitude: float

    def __post_init__(self) -> None:
        if not -90 <= self.latitude <= 90:
            raise ValueError("latitude must be between -90 and 90 degrees")
        if not -180 <= self.longitude <= 180:
            raise ValueError("longitude must be between -180 and 180 degrees")


@dataclass(frozen=True)
class TimingAnchor:
    distance_m: float
    elapsed_seconds: float


@dataclass(frozen=True)
class RouteCheckpoint:
    sequence: int
    distance_m: float
    coordinate: RouteCoordinate
    estimated_arrival: datetime


def _distance_m(a: RouteCoordinate, b: RouteCoordinate) -> float:
    lat1, lat2 = radians(a.latitude), radians(b.latitude)
    delta_lat = lat2 - lat1
    delta_lon = radians(b.longitude - a.longitude)
    haversine = (
        sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    )
    return 2 * EARTH_RADIUS_M * asin(sqrt(min(1.0, haversine)))


def _interpolate_coordinate(
    start: RouteCoordinate, end: RouteCoordinate, fraction: float
) -> RouteCoordinate:
    """Interpolate along a segment on the sphere, including the antimeridian."""
    if fraction <= 0:
        return start
    if fraction >= 1:
        return end

    lat1, lon1 = radians(start.latitude), radians(start.longitude)
    lat2, lon2 = radians(end.latitude), radians(end.longitude)
    angular_distance = _distance_m(start, end) / EARTH_RADIUS_M
    if angular_distance < 1e-12:
        return start

    sin_distance = sin(angular_distance)
    start_weight = sin((1 - fraction) * angular_distance) / sin_distance
    end_weight = sin(fraction * angular_distance) / sin_distance
    x = start_weight * cos(lat1) * cos(lon1) + end_weight * cos(lat2) * cos(lon2)
    y = start_weight * cos(lat1) * sin(lon1) + end_weight * cos(lat2) * sin(lon2)
    z = start_weight * sin(lat1) + end_weight * sin(lat2)
    latitude = atan2(z, sqrt(x * x + y * y))
    longitude = atan2(y, x)
    return RouteCoordinate(latitude=degrees(latitude), longitude=degrees(longitude))


def _coordinate_at_distance(
    points: Sequence[RouteCoordinate], cumulative: Sequence[float], distance_m: float
) -> RouteCoordinate:
    if distance_m <= 0:
        return points[0]
    if distance_m >= cumulative[-1]:
        return points[-1]

    index = bisect_left(cumulative, distance_m)
    fraction = (distance_m - cumulative[index - 1]) / (
        cumulative[index] - cumulative[index - 1]
    )
    return _interpolate_coordinate(points[index - 1], points[index], fraction)


def _elapsed_at_distance(
    distance_m: float,
    total_distance_m: float,
    duration_seconds: float,
    anchors: Sequence[TimingAnchor],
) -> float:
    if not anchors:
        return duration_seconds * distance_m / total_distance_m

    timing = [
        TimingAnchor(0, 0),
        *anchors,
        TimingAnchor(total_distance_m, duration_seconds),
    ]
    for start, end in itertools.pairwise(timing):
        if distance_m <= end.distance_m:
            span = end.distance_m - start.distance_m
            if span <= 0:
                return end.elapsed_seconds
            fraction = (distance_m - start.distance_m) / span
            return start.elapsed_seconds + fraction * (
                end.elapsed_seconds - start.elapsed_seconds
            )
    return duration_seconds


def progress(points):
    cumulative = [0.0]
    for start, end in itertools.pairwise(points):
        cumulative.append(cumulative[-1] + _distance_m(start, end))
    return cumulative


def generate_checkpoints(
    route: Sequence[RouteCoordinate],
    interval_m: float,
    departure_time: datetime,
    duration_seconds: float,
    timing_anchors: Sequence[TimingAnchor] = (),
) -> tuple[RouteCheckpoint, ...]:
    """Sample the route polyline and estimate each arrival from provider timings.

    Without provider timing anchors, elapsed time is interpolated linearly by
    cumulative route distance. With anchors, interpolation is piecewise between
    cumulative distance/time values. Both methods preserve the supplied total ETA.
    """
    if len(route) < 2:
        raise ValueError("route must contain at least two coordinates")
    if not isfinite(interval_m) or interval_m <= 0:
        raise ValueError("checkpoint interval must be greater than zero")
    if not isfinite(duration_seconds) or duration_seconds < 0:
        raise ValueError("route duration cannot be negative")
    if departure_time.tzinfo is None or departure_time.utcoffset() is None:
        raise ValueError("departure time must include a timezone")

    points: list[RouteCoordinate] = [route[0]]
    for point in route[1:]:
        if point != points[-1]:
            points.append(point)
    if len(points) < 2:
        raise ValueError("route geometry must have non-zero length")

    cumulative = progress(points)
    total_distance_m = cumulative[-1]
    if total_distance_m <= 0:
        raise ValueError("route geometry must have non-zero length")

    previous_distance = 0.0
    previous_elapsed = 0.0
    for anchor in timing_anchors:
        if (
            not isfinite(anchor.distance_m)
            or not isfinite(anchor.elapsed_seconds)
            or not 0 < anchor.distance_m < total_distance_m
        ):
            raise ValueError("timing anchors must be inside the route endpoints")
        if anchor.distance_m <= previous_distance:
            raise ValueError("timing anchor distances must be strictly increasing")
        if (
            anchor.elapsed_seconds < previous_elapsed
            or anchor.elapsed_seconds > duration_seconds
        ):
            raise ValueError(
                "timing anchor times must be monotonic and within route duration"
            )
        previous_distance = anchor.distance_m
        previous_elapsed = anchor.elapsed_seconds

    distances = [0.0]
    next_distance = interval_m
    while next_distance < total_distance_m:
        distances.append(next_distance)
        next_distance += interval_m
    if total_distance_m - distances[-1] > 1e-6:
        distances.append(total_distance_m)

    checkpoints = []
    for sequence, distance_m in enumerate(distances):
        elapsed = _elapsed_at_distance(
            distance_m, total_distance_m, duration_seconds, timing_anchors
        )
        checkpoints.append(
            RouteCheckpoint(
                sequence=sequence,
                distance_m=distance_m,
                coordinate=_coordinate_at_distance(points, cumulative, distance_m),
                estimated_arrival=departure_time + timedelta(seconds=elapsed),
            )
        )
    return tuple(checkpoints)
