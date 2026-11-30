from unittest.mock import MagicMock, patch

from django.test import Client, SimpleTestCase, override_settings
from rest_framework.test import APIRequestFactory, force_authenticate

from .authentication import SupabasePrincipal
from .organizations import MyOrganizationsView
from .tenant_data import ProjectsView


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


class MyOrganizationsEndpointTests(SimpleTestCase):
    @override_settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_test",
    )
    @patch("core.organizations.urlopen")
    def test_forwards_verified_user_token_and_filters_by_user(self, mock_urlopen):
        response_obj = MagicMock()
        response_obj.__enter__.return_value.read.return_value = b"[]"
        mock_urlopen.return_value = response_obj
        request = APIRequestFactory().get("/api/v1/organizations/")
        user = SupabasePrincipal(
            id="00000000-0000-0000-0000-000000000001",
            access_token="verified.jwt.token",
        )
        force_authenticate(request, user=user)

        response = MyOrganizationsView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"results": []})
        sent_request = mock_urlopen.call_args.args[0]
        self.assertIn("user_id=eq.", sent_request.full_url)
        self.assertIn(user.id, sent_request.full_url)
        self.assertEqual(sent_request.get_header("Authorization"), "Bearer verified.jwt.token")
        self.assertEqual(sent_request.get_header("Apikey"), "sb_publishable_test")

    def test_missing_supabase_token_is_rejected(self):
        request = APIRequestFactory().get("/api/v1/organizations/")
        force_authenticate(request, user=SupabasePrincipal(id="user-1"))

        response = MyOrganizationsView.as_view()(request)

        self.assertEqual(response.status_code, 401)

    @override_settings(SUPABASE_URL="", SUPABASE_PUBLISHABLE_KEY="")
    def test_missing_supabase_configuration_returns_503(self):
        request = APIRequestFactory().get("/api/v1/organizations/")
        force_authenticate(
            request,
            user=SupabasePrincipal(id="user-1", access_token="verified.jwt"),
        )

        response = MyOrganizationsView.as_view()(request)

        self.assertEqual(response.status_code, 503)


class TenantCollectionEndpointTests(SimpleTestCase):
    organization_id = "00000000-0000-0000-0000-000000000001"

    def make_request(self, method="get", path=None):
        factory = APIRequestFactory()
        request = getattr(factory, method)(
            path or f"/api/v1/projects/?organization_id={self.organization_id}"
        )
        force_authenticate(
            request,
            user=SupabasePrincipal(id="user-1", access_token="verified.jwt"),
        )
        return request

    def test_rejects_invalid_organization_identifier(self):
        request = self.make_request(path="/api/v1/projects/?organization_id=not-a-uuid")

        response = ProjectsView.as_view()(request)

        self.assertEqual(response.status_code, 400)

    @override_settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_test",
    )
    @patch("core.tenant_data.urlopen")
    def test_projects_are_fetched_with_user_jwt_and_organization_filter(self, mock_urlopen):
        response_obj = MagicMock()
        response_obj.__enter__.return_value.read.return_value = b"[]"
        mock_urlopen.return_value = response_obj

        response = ProjectsView.as_view()(self.make_request())

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"results": [], "limit": 100})
        sent_request = mock_urlopen.call_args.args[0]
        self.assertIn(f"organization_id=eq.{self.organization_id}", sent_request.full_url)
        self.assertEqual(sent_request.get_header("Authorization"), "Bearer verified.jwt")
        self.assertEqual(sent_request.get_header("Apikey"), "sb_publishable_test")

    @override_settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_test",
    )
    @patch("core.tenant_data.urlopen")
    def test_supabase_forbidden_response_is_not_bypassed(self, mock_urlopen):
        from urllib.error import HTTPError

        mock_urlopen.side_effect = HTTPError(
            "https://example.supabase.co/rest/v1/projects",
            403,
            "Forbidden",
            hdrs=None,
            fp=None,
        )

        response = ProjectsView.as_view()(self.make_request())

        self.assertEqual(response.status_code, 401)

    @override_settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_PUBLISHABLE_KEY="sb_publishable_test",
    )
    @patch("core.tenant_data.urlopen")
    def test_unexpected_supabase_payload_returns_503(self, mock_urlopen):
        response_obj = MagicMock()
        response_obj.__enter__.return_value.read.return_value = b'{"unexpected": true}'
        mock_urlopen.return_value = response_obj

        response = ProjectsView.as_view()(self.make_request())

        self.assertEqual(response.status_code, 503)

    def test_write_methods_are_not_exposed(self):
        response = ProjectsView.as_view()(self.make_request(method="post"))

        self.assertEqual(response.status_code, 405)
