from dataclasses import dataclass
from math import isfinite

from django.conf import settings
from django.core.cache import cache

from apps.analysis.domain.checkpoints import RouteCoordinate, TimingAnchor, progress

from .transport import ProviderError, cache_key, heigit


@dataclass
class TruckRoute:
    points: list[RouteCoordinate]
    seconds: float
    anchors: list[TimingAnchor]
    distances: list[float]
    via: str


def parse_route(feature):
    points = [RouteCoordinate(y, x) for x, y, *_ in feature["geometry"]["coordinates"]]
    distances = progress(points)
    properties = feature["properties"]
    duration = float(properties["summary"]["duration"])
    if not isfinite(duration) or duration <= 0 or not 0 < distances[-1] <= 6100000:
        raise ValueError
    anchors = []
    elapsed = longest = 0
    via = ""
    for leg in properties.get("segments", []):
        for step in leg.get("steps", []):
            elapsed += step["duration"]
            distance = distances[step["way_points"][-1]]
            if step.get("name") and step["name"] != "-" and step["distance"] > longest:
                longest = step["distance"]
                via = step["name"]
            if (
                not anchors or distance > anchors[-1].distance_m
            ) and 0 < distance < distances[-1]:
                anchors.append(TimingAnchor(distance, min(elapsed, duration)))
    return TruckRoute(points, duration, anchors, distances, via)


def alternatives(origin, destination):
    ends = [
        RouteCoordinate(float(v["latitude"]), float(v["longitude"]))
        for v in (origin, destination)
    ]
    key = cache_key("hgv", (settings.ORS_BASE, ends))
    cached = cache.get(key)
    if cached is not None:
        return cached
    body = {"coordinates": [[p.longitude, p.latitude] for p in ends]}
    if progress(ends)[-1] <= 100000:
        body["alternative_routes"] = {
            "target_count": 3,
            "share_factor": 0.85,
            "weight_factor": 1.6,
        }
    features = heigit(settings.ORS_BASE + "/directions/driving-hgv/geojson", body=body)
    routes = []
    seen = set()
    for feature in features:
        try:
            route = parse_route(feature)
        except (KeyError, TypeError, ValueError, IndexError, OverflowError):
            raise ProviderError(
                "invalid_route",
                "The routing service returned invalid geometry or timing.",
            ) from None
        signature = tuple(
            dict.fromkeys(
                (round(p.latitude, 5), round(p.longitude, 5)) for p in route.points
            )
        )
        if signature not in seen:
            routes.append(route)
            seen.add(signature)
        if len(routes) == 3:
            break
    if not routes:
        raise ProviderError("no_route", "No truck route connects these locations.", 422)
    cache.set(key, routes, 900)
    return routes
