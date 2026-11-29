from django.test import Client, SimpleTestCase

class HealthEndpointTests(SimpleTestCase):
    def test_health_endpoint_reports_database_state(self):
        response = Client().get("/api/v1/health/")
        self.assertIn(response.status_code, (200, 503))
        self.assertIn(response.json()["database"], ("ok", "unavailable"))
