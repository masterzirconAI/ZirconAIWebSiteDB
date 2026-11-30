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


from io import StringIO
from django.core.management import call_command
from django.core.management.base import CommandError
from unittest.mock import patch


class BootstrapOrganizationOwnerCommandTests(SimpleTestCase):
    @override_settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_SECRET_KEY="server-only-test-secret",
    )
    @patch("core.management.commands.bootstrap_organization_owner.Command._request")
    def test_default_run_is_dry_run_and_does_not_create_records(self, mock_request):
        mock_request.side_effect = [
            {"users": [{"id": "user-123", "email": "owner@example.com", "email_confirmed_at": "2026-01-01T00:00:00Z"}]},
            [],
        ]
        output = StringIO()

        call_command(
            "bootstrap_organization_owner",
            email="owner@example.com",
            organization_name="ZirconAI",
            organization_slug="zirconai",
            stdout=output,
        )

        self.assertIn("DRY RUN", output.getvalue())
        self.assertEqual(mock_request.call_count, 2)
        self.assertEqual(
            [call.args[0] for call in mock_request.call_args_list],
            ["GET", "GET"],
        )

    @override_settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_SECRET_KEY="server-only-test-secret",
    )
    @patch("core.management.commands.bootstrap_organization_owner.Command._request")
    def test_apply_requires_explicit_confirmation(self, mock_request):
        with self.assertRaises(CommandError):
            call_command(
                "bootstrap_organization_owner",
                email="owner@example.com",
                organization_name="ZirconAI",
                organization_slug="zirconai",
                apply=True,
            )
        mock_request.assert_not_called()

    @override_settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_SECRET_KEY="server-only-test-secret",
    )
    @patch("core.management.commands.bootstrap_organization_owner.Command._request")
    def test_apply_creates_org_owner_and_audit_record(self, mock_request):
        mock_request.side_effect = [
            {"users": [{"id": "user-123", "email": "owner@example.com", "email_confirmed_at": "2026-01-01T00:00:00Z"}]},
            [],
            [{"id": "org-123"}],
            [{"id": "membership-123"}],
            None,
        ]

        call_command(
            "bootstrap_organization_owner",
            email="owner@example.com",
            organization_name="ZirconAI",
            organization_slug="zirconai",
            apply=True,
            confirm="CREATE_ORG_AND_OWNER",
            stdout=StringIO(),
        )

        self.assertEqual(mock_request.call_count, 5)
        membership_call = mock_request.call_args_list[3]
        self.assertEqual(membership_call.args[0], "POST")
        self.assertEqual(
            membership_call.args[2],
            {"organization_id": "org-123", "user_id": "user-123", "role": "owner"},
        )

    @override_settings(
        SUPABASE_URL="https://example.supabase.co",
        SUPABASE_SECRET_KEY="server-only-test-secret",
    )
    @patch("core.management.commands.bootstrap_organization_owner.Command._request")
    def test_unconfirmed_auth_user_is_rejected(self, mock_request):
        mock_request.return_value = {
            "users": [{"id": "user-123", "email": "owner@example.com", "email_confirmed_at": None}]
        }

        with self.assertRaises(CommandError):
            call_command(
                "bootstrap_organization_owner",
                email="owner@example.com",
                organization_name="ZirconAI",
                organization_slug="zirconai",
            )

        self.assertEqual(mock_request.call_count, 1)


class ManageOrganizationMemberCommandTests(SimpleTestCase):
    org_id = "00000000-0000-0000-0000-000000000010"
    actor_id = "00000000-0000-0000-0000-000000000001"
    member_id = "00000000-0000-0000-0000-000000000002"

    def _base_responses(self, actor_role="owner", memberships=None):
        return [
            {"users": [
                {"id": self.actor_id, "email": "owner@example.com", "email_confirmed_at": "2026-01-01"},
                {"id": self.member_id, "email": "member@example.com", "email_confirmed_at": "2026-01-01"},
            ]},
            [{"id": self.org_id, "name": "ZirconAI", "slug": "zirconai", "status": "active"}],
            memberships if memberships is not None else [
                {"id": "membership-owner", "user_id": self.actor_id, "role": actor_role, "created_at": "2026-01-01"},
                {"id": "membership-member", "user_id": self.member_id, "role": "observer", "created_at": "2026-01-01"},
            ],
        ]

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="server-secret")
    @patch("core.management.commands.manage_organization_member.Command._request")
    def test_list_is_read_only_and_requires_owner(self, mock_request):
        mock_request.side_effect = self._base_responses()
        output = StringIO()
        call_command(
            "manage_organization_member",
            organization_id=self.org_id,
            actor_email="owner@example.com",
            action="list",
            stdout=output,
        )
        self.assertIn("member@example.com", output.getvalue())
        self.assertEqual(mock_request.call_count, 3)
        self.assertTrue(all(call.args[0] == "GET" for call in mock_request.call_args_list))

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="server-secret")
    @patch("core.management.commands.manage_organization_member.Command._request")
    def test_non_owner_cannot_manage_members(self, mock_request):
        mock_request.side_effect = self._base_responses(actor_role="developer")
        with self.assertRaises(CommandError):
            call_command(
                "manage_organization_member",
                organization_id=self.org_id,
                actor_email="owner@example.com",
                action="revoke",
                member_email="member@example.com",
                apply=True,
                confirm="MANAGE_ORGANIZATION_MEMBERS",
            )
        self.assertEqual(mock_request.call_count, 3)

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="server-secret")
    @patch("core.management.commands.manage_organization_member.Command._request")
    def test_last_owner_cannot_be_revoked(self, mock_request):
        memberships = [
            {"id": "membership-owner", "user_id": self.actor_id, "role": "owner"},
        ]
        mock_request.side_effect = self._base_responses(memberships=memberships)
        with self.assertRaises(CommandError):
            call_command(
                "manage_organization_member",
                organization_id=self.org_id,
                actor_email="owner@example.com",
                action="revoke",
                member_email="owner@example.com",
                apply=True,
                confirm="MANAGE_ORGANIZATION_MEMBERS",
            )
        self.assertEqual(mock_request.call_count, 3)

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="server-secret")
    @patch("core.management.commands.manage_organization_member.Command._request")
    def test_role_change_requires_confirmation_and_audits_change(self, mock_request):
        mock_request.side_effect = self._base_responses()
        output = StringIO()
        call_command(
            "manage_organization_member",
            organization_id=self.org_id,
            actor_email="owner@example.com",
            action="change-role",
            member_email="member@example.com",
            role="developer",
            stdout=output,
        )
        self.assertIn("DRY RUN", output.getvalue())
        self.assertEqual(mock_request.call_count, 3)

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="server-secret")
    @patch("core.management.commands.manage_organization_member.Command._request")
    def test_revoke_uses_delete_and_writes_audit_log(self, mock_request):
        mock_request.side_effect = self._base_responses() + [None, None]
        call_command(
            "manage_organization_member",
            organization_id=self.org_id,
            actor_email="owner@example.com",
            action="revoke",
            member_email="member@example.com",
            apply=True,
            confirm="MANAGE_ORGANIZATION_MEMBERS",
            stdout=StringIO(),
        )
        self.assertEqual(mock_request.call_args_list[3].args[0], "DELETE")
        self.assertEqual(mock_request.call_args_list[3].kwargs.get("prefer"), "return=minimal")
        self.assertEqual(mock_request.call_args_list[4].args[0], "POST")


class PlatformPilotOverviewTests(SimpleTestCase):
    def make_request(self):
        from rest_framework.test import APIRequestFactory, force_authenticate
        from .authentication import SupabasePrincipal
        request = APIRequestFactory().get("/api/v1/platform/pilot/overview/")
        force_authenticate(
            request,
            user=SupabasePrincipal(id="pilot-user", access_token="verified.jwt"),
        )
        return request

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="server-only")
    @patch("core.platform_pilot._supabase_get")
    def test_registered_pilot_receives_aggregated_overview(self, mock_get):
        mock_get.side_effect = [
            None,  # require_platform_pilot is patched separately below
        ]
        with patch("core.platform_pilot.require_platform_pilot") as gate, patch(
            "core.platform_pilot._supabase_get",
            side_effect=[
                [{"id": "org-1", "name": "ZirconAI", "slug": "zirconai", "status": "active", "created_at": "2026-01-01"}],
                [{"organization_id": "org-1", "user_id": "u1", "role": "owner"}],
                [{"id": 1, "organization_id": "org-1", "action": "membership.invited"}],
            ],
        ):
            from .platform_pilot import PlatformPilotOverviewView
            response = PlatformPilotOverviewView.as_view()(self.make_request())

        gate.assert_called_once_with("pilot-user")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["summary"]["organizations"], 1)
        self.assertEqual(response.data["organizations"][0]["member_count"], 1)
        self.assertEqual(len(response.data["recent_audit"]), 1)

    @override_settings(SUPABASE_URL="https://example.supabase.co", SUPABASE_SECRET_KEY="server-only")
    @patch("core.platform_pilot.require_platform_pilot", side_effect=__import__("rest_framework.exceptions").exceptions.PermissionDenied)
    def test_non_pilot_is_forbidden_before_global_data_is_read(self, gate):
        with patch("core.platform_pilot._supabase_get") as query:
            from .platform_pilot import PlatformPilotOverviewView
            response = PlatformPilotOverviewView.as_view()(self.make_request())

        self.assertEqual(response.status_code, 403)
        query.assert_not_called()
