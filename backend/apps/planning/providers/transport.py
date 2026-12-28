"""Provider failures are translated without logging requests, addresses or keys."""

import logging
import time
from hashlib import sha256

import httpx
from django.conf import settings
from django.core.cache import cache
from rest_framework.exceptions import APIException

log = logging.getLogger(__name__)


class ProviderError(APIException):
    def __init__(self, code, message, status=502):
        self.status_code = status
        super().__init__({"code": code, "detail": message})


def cache_key(group, value):
    return group + ":" + sha256(repr(value).encode()).hexdigest()


def budget(group, limit, count=1, window=60):
    key = f"budget:{group}:{int(time.time()) // window}"
    cache.add(key, 0, window + 1)
    if cache.incr(key, count) > limit:
        raise ProviderError(
            "quota", "Request limit reached. Please try again later.", 429
        )


def heigit(url, *, body=None, params=None):
    if not settings.ORS_API_KEY:
        raise ProviderError(
            "routing_provider_unconfigured",
            "Configure the backend ORS_API_KEY to search places and truck routes.",
            503,
        )
    group = "routing" if body else "search"
    budget(group, 39 if body else 90)
    try:
        result = httpx.request(
            "POST" if body else "GET",
            url,
            headers={"Authorization": settings.ORS_API_KEY},
            json=body,
            params=params,
            timeout=18,
        )
        if result.status_code in (401, 403):
            raise ProviderError(
                "access_denied",
                "HeiGIT denied access. Check the backend key and service permissions.",
                503,
            )
        if result.status_code == 429:
            raise ProviderError(
                "quota", "Provider request limit reached. Try again later.", 429
            )
        if body and result.status_code in (400, 404, 413, 422):
            if "alternative_routes" in body and result.status_code in (400, 413):
                return heigit(url, body={"coordinates": body["coordinates"]})
            raise ProviderError(
                "no_route",
                "No truck route found. Check road access and the 6,000 km routing limit.",
                422,
            )
        result.raise_for_status()
        features = result.json()["features"]
        if not isinstance(features, list):
            raise ValueError
        return features
    except (httpx.HTTPError, ValueError, KeyError, TypeError):
        log.warning("%s provider unavailable", group)
        raise ProviderError(
            "provider_unavailable",
            "The " + group + " service is unavailable. Please retry.",
        ) from None
