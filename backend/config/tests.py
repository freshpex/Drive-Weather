"""Operational API endpoint checks."""

from django.test import TestCase
from django.urls import reverse


class OperationalEndpointTests(TestCase):
    def test_health_endpoint_checks_database_connection(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})

    def test_openapi_schema_endpoint_returns_yaml(self):
        response = self.client.get(reverse("api-schema"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"].split(";", maxsplit=1)[0],
            "application/vnd.oai.openapi",
        )
        self.assertTrue(response.content.startswith(b"openapi: 3.0.3\n"))

    def test_api_docs_endpoint_is_available(self):
        response = self.client.get(reverse("api-docs"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "SwaggerUIBundle")
