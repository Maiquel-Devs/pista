from unittest import mock

from django.db.utils import OperationalError
from django.test import TestCase


class HealthCheckTests(TestCase):
    def test_returns_ok_when_database_responds(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok"})

    def test_returns_503_when_database_is_unavailable(self):
        with mock.patch("core.views.connection.cursor", side_effect=OperationalError):
            response = self.client.get("/health/")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "error", "database": "unavailable"})

    def test_does_not_require_login(self):
        response = self.client.get("/health/")
        self.assertNotEqual(response.status_code, 302)

    def test_only_allows_get(self):
        self.assertEqual(self.client.post("/health/").status_code, 405)
