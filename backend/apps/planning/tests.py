"""Planning request validation and explicit provider readiness tests."""

from django.test import override_settings
from rest_framework.test import APITestCase


class PlanningRequestTests(APITestCase):
    url = "/api/routes/plan/"
    valid_request = {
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

    def test_valid_request_is_accepted_but_never_fabricates_routes(self):
        response = self.client.post(self.url, self.valid_request, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["code"], "routing_provider_unconfigured")

    def test_rejects_naive_departure_timestamp(self):
        payload = {**self.valid_request, "departure_at": "2026-12-28T08:30:00"}
        response = self.client.post(self.url, payload, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("departure_at", response.json())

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

    @override_settings(ORS_API_KEY="configured-test-key")
    def test_configured_key_does_not_claim_unimplemented_routing_works(self):
        response = self.client.post(self.url, self.valid_request, format="json")
        self.assertEqual(response.status_code, 501)
        self.assertEqual(response.json()["code"], "routing_provider_unavailable")
