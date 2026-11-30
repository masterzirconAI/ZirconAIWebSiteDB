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


from unittest.mock import MagicMock, patch
from django.test import override_settings
from rest_framework.test import APIRequestFactory, force_authenticate
from .organizations import MyOrganizationsView
from .authentication import SupabasePrincipal


class MyOrganizationsEndpointTests(SimpleTestCase):
    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_PUBLISHABLE_KEY="sb_publishable_test")
    @patch("core.organizations.urlopen")
    def test_forwards_verified_user_token_to_rls_endpoint(self, mock_urlopen):
        response_obj = MagicMock()
        response_obj.__enter__.return_value.read.return_value = b'[]'
        mock_urlopen.return_value = response_obj
        request = APIRequestFactory().get("/api/v1/organizations/")
        user = SupabasePrincipal(id="00000000-0000-0000-0000-000000000001", access_token="verified.jwt.token")
        force_authenticate(request, user=user)
        response = MyOrganizationsView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"results": []})
        sent_request = mock_urlopen.call_args.args[0]
        self.assertEqual(sent_request.get_header("Authorization"), "Bearer verified.jwt.token")
        self.assertEqual(sent_request.get_header("Apikey"), "sb_publishable_test")

    def test_missing_token_is_rejected(self):
        request = APIRequestFactory().get("/api/v1/organizations/")
        force_authenticate(request, user=SupabasePrincipal(id="user-1"))
        response = MyOrganizationsView.as_view()(request)
        self.assertEqual(response.status_code, 401)


from .tenant_data import ProjectsView


class TenantCollectionEndpointTests(SimpleTestCase):
    def test_rejects_invalid_organization_identifier(self):
        request = APIRequestFactory().get("/api/v1/projects/?organization_id=not-a-uuid")
        force_authenticate(request, user=SupabasePrincipal(id="user-1", access_token="jwt"))
        response = ProjectsView.as_view()(request)
        self.assertEqual(response.status_code, 400)

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_PUBLISHABLE_KEY="sb_publishable_test")
    @patch("core.tenant_data.urlopen")
    def test_projects_are_fetched_with_user_jwt_and_organization_filter(self, mock_urlopen):
        response_obj = MagicMock()
        response_obj.__enter__.return_value.read.return_value = b'[]'
        mock_urlopen.return_value = response_obj
        org_id = "00000000-0000-0000-0000-000000000001"
        request = APIRequestFactory().get(f"/api/v1/projects/?organization_id={org_id}")
        force_authenticate(request, user=SupabasePrincipal(id="user-1", access_token="verified.jwt"))
        response = ProjectsView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["results"], [])
        sent_request = mock_urlopen.call_args.args[0]
        self.assertIn(f"organization_id=eq.{org_id}", sent_request.full_url)
        self.assertEqual(sent_request.get_header("Authorization"), "Bearer verified.jwt")
