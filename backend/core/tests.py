from unittest.mock import patch

from django.test import SimpleTestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from .identity import CurrentUserView
from .tenant_api import OrganizationResourcesView


class FakeUser:
    id = "11111111-1111-4111-8111-111111111111"
    pk = id
    email = "pilot@example.test"
    is_authenticated = True


class IdentityEndpointTests(SimpleTestCase):
    def test_identity_endpoint_returns_verified_subject(self):
        request = APIRequestFactory().get("/api/v1/me/")
        force_authenticate(request, user=FakeUser())
        response = CurrentUserView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["id"], FakeUser.id)


class TenantResourceApiTests(SimpleTestCase):
    @patch("core.tenant_api._query_rows")
    @patch("core.tenant_api.require_membership")
    def test_projects_are_scoped_to_requested_organization(self, membership_mock, rows_mock):
        rows_mock.return_value = [{"id": "p-1", "code": "P-001", "name": "Migration"}]
        request = APIRequestFactory().get("/api/v1/organizations/22222222-2222-4222-8222-222222222222/projects/")
        force_authenticate(request, user=FakeUser())
        response = OrganizationResourcesView.as_view()(
            request, organization_id="22222222-2222-4222-8222-222222222222", resource="projects"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["items"][0]["code"], "P-001")
        membership_mock.assert_called_once()

    @patch("core.tenant_api.require_membership")
    def test_unknown_resource_is_rejected(self, membership_mock):
        request = APIRequestFactory().get("/api/v1/organizations/22222222-2222-4222-8222-222222222222/unknown/")
        force_authenticate(request, user=FakeUser())
        response = OrganizationResourcesView.as_view()(
            request, organization_id="22222222-2222-4222-8222-222222222222", resource="unknown"
        )
        self.assertEqual(response.status_code, 400)

    @patch("core.tenant_api._query_rows")
    def test_organization_list_is_filtered_by_authenticated_user(self, rows_mock):
        rows_mock.return_value = [
            {"id": "org-1", "name": "ZirconAI", "slug": "zirconai", "status": "active", "role": "owner"}
        ]
        from .tenant_api import OrganizationListView
        request = APIRequestFactory().get("/api/v1/organizations/")
        force_authenticate(request, user=FakeUser())
        response = OrganizationListView.as_view()(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["items"][0]["slug"], "zirconai")

    @patch("core.tenant_api._query_rows")
    @patch("core.tenant_api.require_membership")
    def test_ai_governance_data_is_restricted_to_privileged_roles(self, membership_mock, rows_mock):
        membership_mock.return_value = "member"
        request = APIRequestFactory().get(
            "/api/v1/organizations/22222222-2222-4222-8222-222222222222/ai-agent-runs/"
        )
        force_authenticate(request, user=FakeUser())
        response = OrganizationResourcesView.as_view()(
            request, organization_id="22222222-2222-4222-8222-222222222222", resource="ai-agent-runs"
        )
        self.assertEqual(response.status_code, 403)
        rows_mock.assert_not_called()
