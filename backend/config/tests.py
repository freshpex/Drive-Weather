"""Operational API endpoint checks."""

import os
import runpy
from pathlib import Path
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured
from django.db.utils import OperationalError
from django.test import SimpleTestCase, TestCase, override_settings
from django.urls import reverse


class OperationalEndpointTests(TestCase):
    def test_root_identifies_api_and_links_to_health_and_docs(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["health"], "/api/health/")

    def test_health_endpoint_checks_database_connection(self):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})

    @patch(
        "config.views.connection.cursor",
        side_effect=OperationalError("private database detail"),
    )
    def test_health_reports_database_failure_without_exposing_connection_details(
        self, _cursor
    ):
        response = self.client.get(reverse("health"))
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json(), {"status": "unavailable", "database": "unavailable"}
        )

    @override_settings(CORS_ALLOWED_ORIGINS=["https://driveweather.vercel.app"])
    def test_production_frontend_receives_cors_headers(self):
        response = self.client.get(
            reverse("health"), HTTP_ORIGIN="https://driveweather.vercel.app"
        )
        self.assertEqual(
            response["Access-Control-Allow-Origin"], "https://driveweather.vercel.app"
        )
        blocked = self.client.get(
            reverse("health"), HTTP_ORIGIN="https://untrusted.example"
        )
        self.assertNotIn("Access-Control-Allow-Origin", blocked)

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


class DeploymentSettingsTests(SimpleTestCase):
    def load_settings(self, **environment):
        with patch.dict(os.environ, environment, clear=True):
            return runpy.run_path(str(Path(__file__).with_name("settings.py")))

    def test_database_host_selects_postgresql_without_an_explicit_engine(self):
        settings = self.load_settings(
            DB_HOST="postgres.example", DB_NAME="driveweather"
        )
        database = settings["DATABASES"]["default"]
        self.assertEqual(database["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(database["HOST"], "postgres.example")
        self.assertEqual(database["CONN_MAX_AGE"], 0)

    def test_postgresql_url_decodes_credentials_and_uses_tls(self):
        settings = self.load_settings(
            DATABASE_URL="postgresql://postgres.project:p%40ss%2Fword@pooler.example:6543/postgres?sslmode=require"
        )
        database = settings["DATABASES"]["default"]
        self.assertEqual(database["PASSWORD"], "p@ss/word")
        self.assertEqual(database["PORT"], "6543")
        self.assertEqual(database["OPTIONS"]["sslmode"], "require")
        self.assertIsNone(database["OPTIONS"]["prepare_threshold"])

    def test_vercel_disables_debug_and_allows_only_configured_and_system_hosts(self):
        settings = self.load_settings(
            VERCEL="1",
            DJANGO_DEBUG="true",
            DJANGO_SECRET_KEY="test-production-key",
            DB_HOST="pooler.example",
            DJANGO_ALLOWED_HOSTS="api.example",
            VERCEL_URL="api-build.vercel.app",
            VERCEL_BRANCH_URL="api-git-dev.vercel.app",
            VERCEL_PROJECT_PRODUCTION_URL="api.vercel.app",
        )
        self.assertFalse(settings["DEBUG"])
        self.assertEqual(
            settings["ALLOWED_HOSTS"],
            [
                "api.example",
                "api-build.vercel.app",
                "api-git-dev.vercel.app",
                "api.vercel.app",
            ],
        )
        self.assertEqual(
            settings["DATABASES"]["default"]["OPTIONS"]["sslmode"], "require"
        )

    def test_vercel_rejects_local_development_secrets(self):
        with self.assertRaises(RuntimeError):
            self.load_settings(VERCEL="1", DB_HOST="pooler.example")

    def test_vercel_rejects_sqlite_instead_of_opening_readonly_files(self):
        with self.assertRaises(ImproperlyConfigured):
            self.load_settings(VERCEL="1", DJANGO_SECRET_KEY="test-production-key")

    def test_invalid_database_url_is_rejected(self):
        with self.assertRaises(ImproperlyConfigured):
            self.load_settings(DATABASE_URL="https://database.example/postgres")

    def test_standalone_local_tests_can_use_sqlite(self):
        settings = self.load_settings()
        self.assertEqual(
            settings["DATABASES"]["default"]["ENGINE"], "django.db.backends.sqlite3"
        )
