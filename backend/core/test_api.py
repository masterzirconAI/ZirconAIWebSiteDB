from unittest.mock import patch

from django.test import SimpleTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate

from .identity import CurrentUserView
from .tenant_api import MonitoringEventIngestionView, OrganizationListView, OrganizationResourcesView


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



class MonitoringIngestionTests(SimpleTestCase):
    endpoint = "/api/v1/monitoring/ingest/"
    payload = {
        "organization_id": "22222222-2222-4222-8222-222222222222",
        "resource_id": "33333333-3333-4333-8333-333333333333",
        "event_type": "heartbeat",
        "severity": "info",
        "title": "Connector heartbeat",
        "source": "unit-test",
        "details": {"status": "ok"},
        "deduplication_key": "heartbeat-001",
    }

    @override_settings(MONITORING_INGESTION_TOKEN="expected-secret")
    def test_rejects_invalid_ingestion_secret(self):
        request = APIRequestFactory().post(
            self.endpoint, self.payload, format="json",
            HTTP_X_ZIRCONAI_INGESTION_KEY="wrong-secret",
        )
        response = MonitoringEventIngestionView.as_view()(request)
        self.assertEqual(response.status_code, 401)

    @override_settings(MONITORING_INGESTION_TOKEN="expected-secret")
    @patch("core.tenant_api._query_one", return_value=None)
    def test_rejects_unknown_or_disabled_monitoring_resource(self, resource_mock):
        request = APIRequestFactory().post(
            self.endpoint, self.payload, format="json",
            HTTP_X_ZIRCONAI_INGESTION_KEY="expected-secret",
        )
        response = MonitoringEventIngestionView.as_view()(request)
        self.assertEqual(response.status_code, 400)
        resource_mock.assert_called_once()

    @override_settings(MONITORING_INGESTION_TOKEN="expected-secret")
    @patch("core.tenant_api._atomic")
    @patch("core.tenant_api._db_cursor")
    @patch("core.tenant_api._query_one", return_value=("resource-id", None, "server"))
    @patch("core.tenant_api._evaluate_alert_rules", return_value=None)
    def test_ingests_event_and_returns_created_status(self, alert_mock, resource_mock, cursor_mock, atomic_mock):
        cursor = cursor_mock.return_value.__enter__.return_value
        now = timezone.now()
        cursor.description = [
            ("id",), ("organization_id",), ("resource_id",), ("event_type",),
            ("severity",), ("title",), ("source",), ("occurred_at",), ("received_at",), ("inserted",),
        ]
        cursor.fetchone.return_value = (
            "event-id", self.payload["organization_id"], self.payload["resource_id"],
            "heartbeat", "info", "Connector heartbeat", "unit-test", now, now, True,
        )
        request = APIRequestFactory().post(
            self.endpoint, self.payload, format="json",
            HTTP_X_ZIRCONAI_INGESTION_KEY="expected-secret",
        )
        response = MonitoringEventIngestionView.as_view()(request)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["event_type"], "heartbeat")
        self.assertNotIn("inserted", response.data)
        self.assertEqual(cursor.execute.call_count, 2)
        alert_mock.assert_called_once()

class AlertEvaluationTests(SimpleTestCase):
    @patch("core.tenant_api._db_cursor")
    @patch("core.tenant_api._query_rows")
    def test_critical_matching_rule_creates_incident_and_audit_entry(self, rules_mock, cursor_mock):
        rules_mock.return_value = [{
            "id": "44444444-4444-4444-8444-444444444444",
            "name": "CPU critical",
            "resource_type": "server",
            "severity": "critical",
            "condition": {"event_type": "cpu_high", "severity_at_least": "error"},
        }]
        cursor = cursor_mock.return_value.__enter__.return_value
        cursor.fetchone.return_value = ("55555555-5555-4555-8555-555555555555",)
        event = {
            "id": "66666666-6666-4666-8666-666666666666",
            "event_type": "cpu_high",
            "severity": "critical",
            "title": "CPU utilization exceeded 95%",
            "source": "agent",
            "occurred_at": timezone.now(),
        }
        from .tenant_api import _evaluate_alert_rules
        incident_id = _evaluate_alert_rules(
            "22222222-2222-4222-8222-222222222222",
            event,
            {"application_id": None, "resource_type": "server"},
        )
        self.assertEqual(incident_id, "55555555-5555-4555-8555-555555555555")
        self.assertEqual(cursor.execute.call_count, 2)

    @patch("core.tenant_api._db_cursor")
    @patch("core.tenant_api._query_rows")
    def test_rule_does_not_match_event_type(self, rules_mock, cursor_mock):
        rules_mock.return_value = [{
            "id": "44444444-4444-4444-8444-444444444444",
            "name": "CPU critical",
            "resource_type": "server",
            "severity": "critical",
            "condition": {"event_type": "memory_high"},
        }]
        from .tenant_api import _evaluate_alert_rules
        incident_id = _evaluate_alert_rules(
            "22222222-2222-4222-8222-222222222222",
            {"id": "event", "event_type": "cpu_high", "severity": "critical",
             "title": "CPU high", "source": "agent", "occurred_at": timezone.now()},
            {"application_id": None, "resource_type": "server"},
        )
        self.assertIsNone(incident_id)
        cursor_mock.assert_not_called()

    @patch("core.tenant_api._db_cursor")
    @patch("core.tenant_api._atomic")
    @patch("core.tenant_api.require_membership", return_value="admin")
    def test_admin_can_create_alert_rule(self, membership_mock, atomic_mock, cursor_mock):
        cursor = cursor_mock.return_value.__enter__.return_value
        cursor.description = [
            ("id",), ("name",), ("resource_type",), ("severity",),
            ("condition",), ("enabled",), ("created_at",),
        ]
        cursor.fetchone.return_value = (
            "77777777-7777-4777-8777-777777777777",
            "CPU critical", "server", "critical",
            {"event_type": "cpu_high", "severity_at_least": "critical"}, True, timezone.now(),
        )
        request = APIRequestFactory().post(
            "/api/v1/organizations/22222222-2222-4222-8222-222222222222/alert-rules/",
            {
                "name": "CPU critical",
                "resource_type": "server",
                "severity": "critical",
                "condition": {"event_type": "cpu_high", "severity_at_least": "critical"},
                "enabled": True,
            },
            format="json",
        )
        force_authenticate(request, user=FakeUser())
        response = OrganizationResourcesView.as_view()(
            request, organization_id="22222222-2222-4222-8222-222222222222", resource="alert-rules"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["name"], "CPU critical")
        membership_mock.assert_called_once()
        self.assertEqual(cursor.execute.call_count, 2)

class IncidentLifecycleTests(SimpleTestCase):
    @patch("core.tenant_api._db_cursor")
    @patch("core.tenant_api._atomic")
    @patch("core.tenant_api.require_membership", return_value="support")
    def test_support_role_can_resolve_incident_and_audit_change(self, membership_mock, atomic_mock, cursor_mock):
        cursor = cursor_mock.return_value.__enter__.return_value
        now = timezone.now()
        cursor.description = [
            ("id",), ("application_id",), ("monitoring_event_id",), ("title",),
            ("severity",), ("status",), ("detected_at",), ("resolved_at",), ("updated_at",),
        ]
        cursor.fetchone.return_value = (
            "88888888-8888-4888-8888-888888888888", None, None,
            "CPU critical", "critical", "resolved", now, now, now,
        )
        request = APIRequestFactory().patch(
            "/api/v1/organizations/22222222-2222-4222-8222-222222222222/incidents/",
            {"incident_id": "88888888-8888-4888-8888-888888888888", "status": "resolved"},
            format="json",
        )
        force_authenticate(request, user=FakeUser())
        response = OrganizationResourcesView.as_view()(
            request, organization_id="22222222-2222-4222-8222-222222222222", resource="incidents"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "resolved")
        membership_mock.assert_called_once()
        self.assertEqual(cursor.execute.call_count, 2)

class AIApprovalDecisionTests(SimpleTestCase):
    @patch("core.tenant_api._db_cursor")
    @patch("core.tenant_api._atomic")
    @patch("core.tenant_api.require_membership", return_value="tech_lead")
    def test_privileged_user_can_record_ai_approval_decision(self, membership_mock, atomic_mock, cursor_mock):
        cursor = cursor_mock.return_value.__enter__.return_value
        now = timezone.now()
        cursor.description = [
            ("id",), ("agent_run_id",), ("operation",), ("proposed_action",),
            ("status",), ("decision_reason",), ("decided_at",),
        ]
        cursor.fetchone.return_value = (
            "99999999-9999-4999-8999-999999999999", None, "publish_release",
            {"release": "v1"}, "approved", "Reviewed by tech lead", now,
        )
        request = APIRequestFactory().patch(
            "/api/v1/organizations/22222222-2222-4222-8222-222222222222/ai-approval-requests/",
            {
                "approval_id": "99999999-9999-4999-8999-999999999999",
                "status": "approved",
                "decision_reason": "Reviewed by tech lead",
            },
            format="json",
        )
        force_authenticate(request, user=FakeUser())
        response = OrganizationResourcesView.as_view()(
            request, organization_id="22222222-2222-4222-8222-222222222222",
            resource="ai-approval-requests",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "approved")
        membership_mock.assert_called_once()
        self.assertEqual(cursor.execute.call_count, 2)

class TaskManagementTests(SimpleTestCase):
    @patch("core.tenant_api._db_cursor")
    @patch("core.tenant_api._atomic")
    @patch("core.tenant_api._query_one", return_value=("project-id",))
    @patch("core.tenant_api.require_membership", return_value="project_manager")
    def test_project_manager_can_create_task_for_organization_project(
        self, membership_mock, project_mock, atomic_mock, cursor_mock
    ):
        cursor = cursor_mock.return_value.__enter__.return_value
        now = timezone.now()
        cursor.description = [
            ("id",), ("project_id",), ("milestone_id",), ("title",), ("description",),
            ("status",), ("priority",), ("assigned_to",), ("due_at",), ("created_at",), ("updated_at",),
        ]
        cursor.fetchone.return_value = (
            "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
            None, "Prepare architecture", "Create solution architecture", "todo", "high", None, None, now, now,
        )
        request = APIRequestFactory().post(
            "/api/v1/organizations/22222222-2222-4222-8222-222222222222/tasks/",
            {
                "project_id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
                "title": "Prepare architecture",
                "description": "Create solution architecture",
                "priority": "high",
            },
            format="json",
        )
        force_authenticate(request, user=FakeUser())
        response = OrganizationResourcesView.as_view()(
            request, organization_id="22222222-2222-4222-8222-222222222222", resource="tasks"
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["status"], "todo")
        membership_mock.assert_called_once()
        project_mock.assert_called_once()
        self.assertEqual(cursor.execute.call_count, 2)

    @patch("core.tenant_api._db_cursor")
    @patch("core.tenant_api._atomic")
    @patch("core.tenant_api.require_membership", return_value="tech_lead")
    def test_tech_lead_can_update_task_status(self, membership_mock, atomic_mock, cursor_mock):
        cursor = cursor_mock.return_value.__enter__.return_value
        now = timezone.now()
        cursor.description = [
            ("id",), ("project_id",), ("milestone_id",), ("title",), ("status",),
            ("priority",), ("assigned_to",), ("due_at",), ("updated_at",),
        ]
        cursor.fetchone.return_value = (
            "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
            "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", None, "Prepare architecture",
            "in_progress", "high", None, None, now,
        )
        request = APIRequestFactory().patch(
            "/api/v1/organizations/22222222-2222-4222-8222-222222222222/tasks/",
            {"task_id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "status": "in_progress"},
            format="json",
        )
        force_authenticate(request, user=FakeUser())
        response = OrganizationResourcesView.as_view()(
            request, organization_id="22222222-2222-4222-8222-222222222222", resource="tasks"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "in_progress")
        membership_mock.assert_called_once()
        self.assertEqual(cursor.execute.call_count, 2)
