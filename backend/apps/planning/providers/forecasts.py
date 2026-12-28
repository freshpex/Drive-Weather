import logging
import time
from datetime import datetime, timedelta, timezone
from urllib.parse import urlparse

import httpx
from django.conf import settings
from django.core.cache import cache

from apps.analysis.domain.weather import normalize_open_meteo_hourly

from .transport import ProviderError, budget, cache_key

log = logging.getLogger(__name__)
UNITS = {"wind_speed_10m": "km/h", "rain": "mm", "showers": "mm", "snowfall": "cm"}
BATCH = 40


def fetch_batch(client, points, start, end):
    for limit, window in [(540, 60), (4600, 3600), (9500, 86400)]:
        budget("weather" + str(window), limit, len(points), window)
    response = client.get(
        settings.WEATHER_URL,
        params={
            "latitude": ",".join(str(p.latitude) for p in points),
            "longitude": ",".join(str(p.longitude) for p in points),
            "hourly": ",".join(UNITS),
            "timezone": "GMT",
            "wind_speed_unit": "kmh",
            "precipitation_unit": "mm",
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
    )
    response.raise_for_status()
    payload = response.json()
    items = payload if isinstance(payload, list) else [payload]
    if len(items) != len(points):
        raise ValueError("Forecast batch size mismatch")
    for point, item in zip(points, items, strict=True):
        if (
            item.get("utc_offset_seconds") != 0
            or not UNITS.items() <= item["hourly_units"].items()
        ):
            continue
        samples = normalize_open_meteo_hourly(item)
        yield point, {s.forecast_at: s for s in samples}


def forecasts(checkpoints):
    if (
        settings.COMMERCIAL_USE
        and urlparse(settings.WEATHER_URL).hostname == "api.open-meteo.com"
    ):
        raise ProviderError(
            "licence",
            "Configure a commercial weather endpoint before commercial use.",
            503,
        )
    today = datetime.now(timezone.utc).date()
    start = max(today, min(p.estimated_arrival for p in checkpoints).date())
    end = min(
        today + timedelta(days=15),
        (max(p.estimated_arrival for p in checkpoints) + timedelta(hours=49)).date(),
    )
    if start > end:
        return {}
    keys = {
        p.coordinate: cache_key(
            "forecast", (settings.WEATHER_URL, p.coordinate, start, end)
        )
        for p in checkpoints
    }
    cached = cache.get_many(keys.values())
    result = {p: cached[k] for p, k in keys.items() if k in cached}
    remaining = [p for p in keys if p not in result]
    deadline = time.monotonic() + 28
    with httpx.Client(timeout=8) as client:
        for i in range(0, len(remaining), BATCH):
            if time.monotonic() > deadline:
                break
            try:
                for point, data in fetch_batch(
                    client, remaining[i : i + BATCH], start, end
                ):
                    result[point] = data
                    cache.set(keys[point], data, 900)
            except (
                httpx.HTTPError,
                ProviderError,
                ValueError,
                KeyError,
                TypeError,
                AttributeError,
            ) as error:
                log.warning("Forecast batch unavailable: %s", type(error).__name__)
                if isinstance(
                    error,
                    (ProviderError, httpx.HTTPStatusError, httpx.TimeoutException),
                ):
                    break
    return result
