from unittest import mock

from django.db import DatabaseError
from django.test import TestCase
from rest_framework.test import APIClient

from .models import AVAILABILITY_WINDOW, Check, Service


class ProbeTests(TestCase):
    def test_healthz_reports_ok(self):
        response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    def test_readyz_reports_ready_when_database_answers(self):
        response = self.client.get("/readyz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ready"})

    def test_readyz_returns_503_when_database_fails(self):
        with mock.patch("checks.views.connection.cursor", side_effect=DatabaseError("down")):
            response = self.client.get("/readyz")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "unavailable"})


class ServiceApiTests(TestCase):
    def setUp(self):
        self.api = APIClient()

    def create_service(self, name="billing"):
        return self.api.post(
            "/api/services/", {"name": name, "url": "https://example.com/health"}, format="json"
        )

    def test_create_service(self):
        response = self.create_service()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["name"], "billing")

    def test_duplicate_service_name_is_rejected(self):
        self.create_service()
        self.assertEqual(self.create_service().status_code, 400)

    def test_new_service_has_no_availability_and_unknown_status(self):
        body = self.create_service().json()
        self.assertIsNone(body["availability"])
        self.assertEqual(body["last_status"], "unknown")

    def test_record_and_list_checks(self):
        service_id = self.create_service().json()["id"]
        url = f"/api/services/{service_id}/checks/"
        created = self.api.post(url, {"ok": True, "latency_ms": 42}, format="json")
        self.assertEqual(created.status_code, 201)
        listed = self.api.get(url).json()
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["latency_ms"], 42)

    def test_negative_latency_is_rejected(self):
        service_id = self.create_service().json()["id"]
        response = self.api.post(
            f"/api/services/{service_id}/checks/", {"ok": True, "latency_ms": -1}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_checks_for_missing_service_is_404(self):
        self.assertEqual(self.api.get("/api/services/999/checks/").status_code, 404)


class AvailabilityTests(TestCase):
    def setUp(self):
        self.service = Service.objects.create(name="search", url="https://example.com/health")

    def add_checks(self, count, ok):
        Check.objects.bulk_create(
            Check(service=self.service, ok=ok, latency_ms=10) for _ in range(count)
        )

    def test_availability_is_share_of_passing_checks(self):
        self.add_checks(3, ok=True)
        self.add_checks(1, ok=False)
        self.assertEqual(self.service.availability(), 75.0)

    def test_last_status_follows_latest_check(self):
        self.add_checks(1, ok=True)
        self.assertEqual(self.service.last_status(), "up")
        self.add_checks(1, ok=False)
        self.assertEqual(self.service.last_status(), "down")

    def test_availability_only_counts_the_recent_window(self):
        self.add_checks(AVAILABILITY_WINDOW, ok=False)
        self.add_checks(AVAILABILITY_WINDOW, ok=True)
        self.assertEqual(self.service.availability(), 100.0)
