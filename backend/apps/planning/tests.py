"""Planning request validation and explicit provider readiness tests."""

from datetime import datetime, timedelta, timezone
from typing import ClassVar
from unittest.mock import patch

import httpx
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APITestCase


class PlanningRequestTests(APITestCase):
    url = "/api/routes/plan/"
    valid_request: ClassVar = {
        "origin": {"label": "Seattle, WA", "latitude": 47.6062, "longitude": -122.3321},
        "destination": {
            "label": "Portland, OR",
            "latitude": 45.5152,
            "longitude": -122.6784,
        },
        "departure_at": "2026-12-28T08:30:00-08:00",
        "load_weight": "30000.00",
        "load_unit": "lb",
        "checkpoint_interval": 10,
        "distance_unit": "mi",
    }

    def setUp(self):
        cache.clear()

    @override_settings(ORS_API_KEY="")
    def test_valid_request_is_accepted_but_never_fabricates_routes(self):
        response = self.client.post(self.url, self.valid_request, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["code"], "routing_provider_unconfigured")

    def test_rejects_naive_departure_timestamp(self):
        payload = {**self.valid_request, "departure_at": "2026-12-28T08:30:00"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("departure_at", response.json())

    def test_rejects_impossible_dates(self):
        response = self.client.post(
            self.url,
            {**self.valid_request, "departure_at": "2027-02-30T18:00:00Z"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_rejects_invalid_coordinates_and_interval(self):
        payload = {
            **self.valid_request,
            "origin": {**self.valid_request["origin"], "latitude": 91},
            "checkpoint_interval": 12,
        }
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("origin", response.json())
        self.assertIn("checkpoint_interval", response.json())

    def test_rejects_negative_or_unreasonable_load(self):
        for value in ("-1", "200000.01"):
            with self.subTest(value=value):
                payload = {**self.valid_request, "load_weight": value}
                response = self.client.post(self.url, payload, format="json")
                self.assertEqual(response.status_code, 400)
                self.assertIn("load_weight", response.json())

    def test_rejects_same_origin_and_destination(self):
        payload = {**self.valid_request, "destination": self.valid_request["origin"]}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("destination", response.json())

    @override_settings(ORS_API_KEY="test")
    @patch("httpx.request")
    def test_autocomplete_coords_and_cache(self, send):
        send.return_value = httpx.Response(
            200,
            request=httpx.Request("GET", "https://example.org"),
            json={
                "features": [
                    {
                        "geometry": {"coordinates": [9.1234567, 10]},
                        "properties": {"name": "City", "countrycode": "DE"},
                    }
                ]
            },
        )
        for _ in range(2):
            response = self.client.get("/api/places/", {"q": "City"})
            self.assertEqual(response.json()[0]["longitude"], 9.123457)
        send.assert_called_once()
        self.assertEqual(self.client.get("/api/places/", {"q": "a"}).status_code, 400)

    @override_settings(ORS_API_KEY="test")
    @patch("httpx.Client.get")
    @patch("httpx.request")
    def test_real_pipeline_with_http_fixtures(self, send, weather):
        start = datetime.now(timezone.utc).replace(
            minute=0, second=0, microsecond=0
        ) + timedelta(hours=1)
        request = httpx.Request("GET", "https://example.org")
        feature = {
            "geometry": {"coordinates": [[0, 0], [0.15, 0], [0.3, 0]]},
            "properties": {
                "summary": {"duration": 7200},
                "segments": [
                    {
                        "steps": [
                            {"duration": 900, "distance": 16679, "way_points": [0, 1]}
                        ]
                    }
                ],
            },
        }
        send.return_value = httpx.Response(
            200, request=request, json={"features": [feature, feature]}
        )
        payload = {
            **self.valid_request,
            "departure_at": start.isoformat(),
            "destination": {"label": "nearby", "latitude": 47.65, "longitude": -122.33},
        }
        day = {
            "utc_offset_seconds": 0,
            "hourly_units": {
                "wind_speed_10m": "km/h",
                "rain": "mm",
                "showers": "mm",
                "snowfall": "cm",
            },
            "hourly": {
                "time": [(start + timedelta(hours=i)).isoformat() for i in range(4)],
                "wind_speed_10m": [1, 2, 3, 100],
                "rain": [0] * 4,
                "snowfall": [0] * 4,
                "showers": [0] * 4,
            },
        }
        weather.return_value = httpx.Response(200, request=request, json=[day] * 4)
        for _ in range(2):
            result = self.client.post(self.url, payload, format="json").json()
            self.assertEqual(len(result["routes"]), 1)
            points = result["routes"][0]["checkpoints"]
            self.assertEqual(len(points), 4)
            self.assertLess(
                datetime.fromisoformat(points[1]["eta"].replace("Z", "+00:00")) - start,
                timedelta(minutes=16),
            )
            self.assertAlmostEqual(points[-1]["forecast"][0]["wind"], 3 / 1.609344)
            self.assertEqual(result["scenarios"][0]["route_id"], "Route A")
            self.assertIsNone(result["scenarios"][1]["route_id"])
            self.assertTrue(result["routes"][0]["metrics"][1]["blocked"])
            self.assertIsNone(result["scenarios"][48]["route_id"])
        self.assertIn("driving-hgv", send.call_args.args[1])
        self.assertEqual(
            send.call_args.kwargs["json"]["alternative_routes"]["target_count"], 3
        )
        send.assert_called_once()
        weather.assert_called_once()
        cache.clear()
        weather.side_effect = httpx.TimeoutException("timeout")
        failed = self.client.post(self.url, payload, format="json").json()
        self.assertTrue(failed["routes"][0]["metrics"][0]["incomplete"])
        self.assertIsNone(failed["scenarios"][0]["route_id"])

    @override_settings(ORS_API_KEY="test")
    @patch("httpx.request")
    def test_long_distance_and_provider_errors(self, send):
        for status, expected in [(403, 503), (429, 429), (404, 422), (500, 502)]:
            send.return_value = httpx.Response(
                status, request=httpx.Request("GET", "https://example.org")
            )
            response = self.client.post(self.url, self.valid_request, format="json")
            self.assertEqual(response.status_code, expected)
            self.assertNotIn("alternative_routes", send.call_args.kwargs["json"])
