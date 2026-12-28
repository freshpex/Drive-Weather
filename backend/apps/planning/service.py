"""Build geometry once, then evaluate the 49 departure scenarios without I/O."""

from bisect import bisect_left
from dataclasses import asdict
from datetime import timedelta

from apps.analysis.domain.checkpoints import generate_checkpoints
from apps.analysis.domain.recommendations import (
    METERS_PER_MILE,
    CheckpointRisk,
    evaluate_route,
    rank_key,
    recommend_route,
)
from apps.analysis.domain.risk import (
    RiskLevel,
    assess_weather_risk,
    pounds_to_kilograms,
)

from .providers.forecasts import forecasts
from .providers.routing import alternatives


def inspect_sample(sample, load):
    if sample is None:
        return None, None
    risk = assess_weather_risk(
        wind_mph=sample.wind_mph,
        rain_in_per_hour=sample.rain_in_per_hour,
        snow_in_per_hour=sample.snow_in_per_hour,
        load_kg=load,
    )
    level = risk.level
    if (risk.missing or sample.partial_rain) and level != RiskLevel.NO_TRAVEL:
        level = None
    return level, {
        "at": sample.forecast_at,
        "wind": sample.wind_mph,
        "rain": None if sample.partial_rain else sample.rain_in_per_hour,
        "snow": sample.snow_in_per_hour,
        "risk": level,
    }


def route_data(route, points, weather, load, name):
    rows = []
    scenarios = [[] for _ in range(49)]
    for point in points:
        coord = point.coordinate
        eta = point.estimated_arrival
        # Hourly accumulations end at the timestamp, not at the start of the hour.
        hour = eta.replace(minute=0, second=0, microsecond=0)
        if hour < eta:
            hour += timedelta(hours=1)
        series = []
        for offset, checks in enumerate(scenarios):
            sample = weather.get(coord, {}).get(hour + timedelta(hours=offset))
            level, data = inspect_sample(sample, load)
            series.append(data)
            checks.append(CheckpointRisk(point.distance_m, level))
        rows.append(
            {
                "distance_m": point.distance_m,
                "eta": eta,
                "position": [coord.latitude, coord.longitude],
                "vertex": bisect_left(route.distances, point.distance_m),
                "forecast": series,
            }
        )
    metrics = [
        evaluate_route(name, points[-1].distance_m, route.seconds, checks)
        for checks in scenarios
    ]
    return {
        "id": name,
        "via": route.via,
        "timing": "road_steps" if route.anchors else "distance_interpolation",
        "geometry": [[p.latitude, p.longitude] for p in route.points],
        "checkpoints": rows,
        "metrics": [asdict(m) for m in metrics],
    }, metrics


def plan_trip(request):
    routes = alternatives(request["origin"], request["destination"])
    interval = request["checkpoint_interval"] * (
        METERS_PER_MILE if request["distance_unit"] == "mi" else 1000
    )
    load = (
        request["load_weight"]
        if request["load_unit"] == "kg"
        else pounds_to_kilograms(request["load_weight"])
    )
    paths = [
        generate_checkpoints(
            r.points, interval, request["departure_at"], r.seconds, r.anchors
        )
        for r in routes
    ]
    weather = forecasts([p for path in paths for p in path])
    results = []
    scores = []
    for i, (r, points) in enumerate(zip(routes, paths, strict=True)):
        data, metrics = route_data(r, points, weather, load, f"Route {chr(65 + i)}")
        results.append(data)
        scores.append(metrics)
    scenarios = []
    for row in zip(*scores, strict=True):
        order = sorted(row, key=lambda m: (m.blocked, m.incomplete, rank_key(m)))
        scenarios.append(
            {**asdict(recommend_route(row)), "order": [m.route_id for m in order]}
        )
    return {
        "routes": results,
        "scenarios": scenarios,
        "departure_at": request["departure_at"],
        "profile": "driving-hgv",
    }
