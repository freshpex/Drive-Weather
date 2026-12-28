from django.conf import settings
from django.core.cache import cache

from apps.analysis.domain.checkpoints import RouteCoordinate

from .transport import cache_key, heigit


def places(query):
    key = cache_key("places", (settings.PHOTON_URL, query.casefold()))
    results = cache.get(key)
    if results is not None:
        return results
    results = []
    for item in heigit(
        settings.PHOTON_URL, params={"q": query, "limit": 6, "lang": "en"}
    ):
        try:
            p = item["properties"]
            x, y = item["geometry"]["coordinates"][:2]
            point = RouteCoordinate(round(y, 6), round(x, 6))
            road = " ".join(filter(None, [p.get("housenumber"), p.get("street")]))
            parts = [
                p.get("name"),
                road,
                p.get("city"),
                p.get("state"),
                p.get("country"),
            ]
            label = ", ".join(dict.fromkeys(filter(None, parts)))
            if label:
                results.append(
                    {
                        "label": label[:200],
                        "latitude": point.latitude,
                        "longitude": point.longitude,
                        "country_code": p.get("countrycode") or "",
                    }
                )
        except (KeyError, ValueError, TypeError, AttributeError):
            continue
    cache.set(key, results, 3600)
    return results
