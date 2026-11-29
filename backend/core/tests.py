from django.test import Client, SimpleTestCase


class HealthEndpointTests(SimpleTestCase):
    def test_health_endpoint_reports_database_state(self):
        response = Client().get("/api/v1/health/")
        self.assertIn(response.status_code, (200, 503))
        self.assertIn(response.json()["database"], ("ok", "unavailable"))

    def test_current_user_requires_authentication(self):
        response = Client().get("/api/v1/me/")
        self.assertEqual(response.status_code, 401)

    def test_current_user_rejects_malformed_bearer_header(self):
        response = Client().get("/api/v1/me/", HTTP_AUTHORIZATION="Bearer invalid")
        self.assertEqual(response.status_code, 401)
