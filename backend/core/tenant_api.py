import hmac
import json
from uuid import UUID

from django.conf import settings
from django.db import IntegrityError, connection, transaction
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


# Identifiers and projections are fixed here; request input can never become SQL identifiers.
RESOURCE_CONFIG = {
    "projects": ("projects", "id, code, name, description, lifecycle_stage, status, created_at, updated_at", "created_at"),
    "applications": ("applications", "id, project_id, name, ownership_type, criticality, status, created_at, updated_at", "created_at"),
    "incidents": ("incidents", "id, application_id, monitoring_event_id, title, severity, status, detected_at, resolved_at, created_at, updated_at", "created_at"),
    "service-requests": ("service_requests", "id, application_id, reference, title, description, request_type, priority, status, created_at, updated_at", "created_at"),
    "maintenance-plans": ("maintenance_plans", "id, application_id, maintenance_type, title, description, cadence, next_due_at, status, created_at, updated_at", "created_at"),
    "crm-contacts": ("crm_contacts", "id, company_name, first_name, last_name, email, phone, lifecycle_status, source, created_at, updated_at", "created_at"),
    "crm-opportunities": ("crm_opportunities", "id, contact_id, name, stage, amount, currency, expected_close_date, created_at, updated_at", "created_at"),
    "monitoring-events": ("monitoring_events", "id, resource_id, event_type, severity, title, details, source, occurred_at, received_at", "received_at"),
    "tasks": ("project_tasks", "id, project_id, milestone_id, title, description, status, priority, assigned_to, due_at, created_at, updated_at", "created_at"),
    "milestones": ("project_milestones", "id, project_id, name, description, due_date, status, created_at, updated_at", "created_at"),
    "deliverables": ("project_deliverables", "id, project_id, title, deliverable_type, status, storage_path, version, approved_by, approved_at, created_at", "created_at"),
    "decisions": ("project_decisions", "id, project_id, title, decision, rationale, decided_by, decided_at", "decided_at"),
    "approval-requests": ("approval_requests", "id, project_id, requested_by, approver_id, action_type, payload, status, reason, decided_at, created_at", "created_at"),
    "ai-agent-runs": ("ai_agent_runs", "id, project_id, agent_name, provider, model, task_type, input_summary, output_summary, status, tokens_input, tokens_output, cost_amount, cost_currency, started_at, completed_at, created_at", "created_at"),
    "ai-approval-requests": ("ai_approval_requests", "id, agent_run_id, requested_by, approver_id, operation, proposed_action, status, decision_reason, decided_at, created_at", "created_at"),
    "alert-rules": ("alert_rules", "id, name, resource_type, severity, condition, enabled, created_at", "created_at"),
}


def _db_cursor():
    return connection.cursor()


def _atomic():
    return transaction.atomic()


def _query_rows(query, params):
    with _db_cursor() as cursor:
        cursor.execute(query, params)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _query_one(query, params):
    with _db_cursor() as cursor:
        cursor.execute(query, params)
        return cursor.fetchone()


def require_membership(organization_id, user_id, write=False):
    row = _query_one(
        "SELECT role FROM public.organization_memberships "
        "WHERE organization_id = %s AND user_id = %s",
        [str(organization_id), str(user_id)],
    )
    if not row:
        raise PermissionDenied("You are not a member of this organization.")
    role = row[0]
    if write and role not in {"owner", "pilot", "admin", "project_manager", "tech_lead"}:
        raise PermissionDenied("Your organization role cannot perform this operation.")
    return role


class OrganizationListView(APIView):
    """List only organizations for which the authenticated user has a membership."""

    def get(self, request):
        organizations = _query_rows(
            "SELECT o.id, o.name, o.slug, o.status, m.role "
            "FROM public.organizations o "
            "JOIN public.organization_memberships m ON m.organization_id = o.id "
            "WHERE m.user_id = %s AND o.status = 'active' "
            "ORDER BY o.name",
            [str(request.user.id)],
        )
        return Response({"items": organizations})


class OrganizationResourcesView(APIView):
    """Tenant-scoped read API. Resource names and SQL projections are allow-listed."""

    def get(self, request, organization_id, resource):
        role = require_membership(organization_id, request.user.id)
        if resource in {"approval-requests", "ai-agent-runs", "ai-approval-requests", "alert-rules"} and role not in {"owner", "pilot", "admin", "tech_lead"}:
            raise PermissionDenied("Your organization role cannot access governance and alert-rule data.")
        config = RESOURCE_CONFIG.get(resource)
        if not config:
            raise ValidationError({"resource": "Unsupported resource."})
        table, projection, order_column = config
        try:
            limit = min(max(int(request.query_params.get("limit", 50)), 1), 100)
            offset = max(int(request.query_params.get("offset", 0)), 0)
        except (TypeError, ValueError):
            raise ValidationError({"pagination": "limit and offset must be integers."})
        rows = _query_rows(
            f"SELECT {projection} FROM public.{table} "
            f"WHERE organization_id = %s ORDER BY {order_column} DESC LIMIT %s OFFSET %s",
            [str(organization_id), limit, offset],
        )
        return Response({"items": rows, "limit": limit, "offset": offset})

    def patch(self, request, organization_id, resource):
        if not isinstance(request.data, dict):
            raise ValidationError({"body": "A JSON object is required."})
        if resource == "tasks":
            role = require_membership(organization_id, request.user.id)
            if role not in {"owner", "pilot", "admin", "project_manager", "tech_lead"}:
                raise PermissionDenied("Your organization role cannot update project tasks.")
            try:
                task_id = str(UUID(str(request.data.get("task_id", ""))))
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValidationError({"task_id": "A valid task UUID is required."}) from exc
            status = request.data.get("status")
            priority = request.data.get("priority")
            allowed_statuses = {"todo", "in_progress", "blocked", "done", "cancelled"}
            allowed_priorities = {"low", "medium", "high", "urgent"}
            if status is not None and (not isinstance(status, str) or status.strip().lower() not in allowed_statuses):
                raise ValidationError({"status": "Allowed values: todo, in_progress, blocked, done, cancelled."})
            if priority is not None and (not isinstance(priority, str) or priority.strip().lower() not in allowed_priorities):
                raise ValidationError({"priority": "Allowed values: low, medium, high, urgent."})
            status = status.strip().lower() if isinstance(status, str) else status
            priority = priority.strip().lower() if isinstance(priority, str) else priority
            if status is None and priority is None:
                raise ValidationError({"fields": "Provide status or priority to update."})
            with _atomic():
                with _db_cursor() as cursor:
                    cursor.execute(
                        "UPDATE public.project_tasks SET status = COALESCE(%s, status), "
                        "priority = COALESCE(%s, priority), updated_at = now() "
                        "WHERE id = %s AND organization_id = %s "
                        "RETURNING id, project_id, milestone_id, title, status, priority, assigned_to, due_at, updated_at",
                        [status, priority, task_id, str(organization_id)],
                    )
                    row = cursor.fetchone()
                    if not row:
                        return Response({"detail": "Task not found."}, status=404)
                    columns = [column[0] for column in cursor.description]
                    task = dict(zip(columns, row))
                    cursor.execute(
                        "INSERT INTO public.audit_logs "
                        "(organization_id, actor_user_id, action, entity_type, entity_id, metadata) "
                        "VALUES (%s, %s, %s, %s, %s, %s::jsonb)",
                        [str(organization_id), str(request.user.id), "project_task.updated", "project_task",
                         str(task_id), json.dumps({"status": status, "priority": priority})],
                    )
            return Response(task)
        if resource == "ai-approval-requests":
            role = require_membership(organization_id, request.user.id)
            if role not in {"owner", "pilot", "admin", "tech_lead"}:
                raise PermissionDenied("Your organization role cannot decide AI approval requests.")
            try:
                approval_id = str(UUID(str(request.data.get("approval_id", ""))))
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValidationError({"approval_id": "A valid approval UUID is required."}) from exc
            decision = str(request.data.get("status", "")).strip().lower()
            reason = str(request.data.get("decision_reason", "")).strip()
            if decision not in {"approved", "rejected"}:
                raise ValidationError({"status": "Allowed decisions: approved or rejected."})
            if len(reason) > 2000:
                raise ValidationError({"decision_reason": "Maximum length is 2000 characters."})
            with _atomic():
                with _db_cursor() as cursor:
                    cursor.execute(
                        "UPDATE public.ai_approval_requests "
                        "SET status = %s, approver_id = %s, decision_reason = %s, decided_at = now() "
                        "WHERE id = %s AND organization_id = %s AND status = 'pending' "
                        "RETURNING id, agent_run_id, operation, proposed_action, status, decision_reason, decided_at",
                        [decision, str(request.user.id), reason, approval_id, str(organization_id)],
                    )
                    row = cursor.fetchone()
                    if not row:
                        return Response({"detail": "Pending AI approval request not found."}, status=404)
                    columns = [column[0] for column in cursor.description]
                    approval = dict(zip(columns, row))
                    cursor.execute(
                        "INSERT INTO public.audit_logs "
                        "(organization_id, actor_user_id, action, entity_type, entity_id, metadata) "
                        "VALUES (%s, %s, %s, %s, %s, %s::jsonb)",
                        [str(organization_id), str(request.user.id), "ai.approval_decided",
                         "ai_approval_request", str(approval_id),
                         json.dumps({"decision": decision, "reason": reason})],
                    )
            # This records a human decision only. It never executes the proposed action.
            return Response(approval)
        if resource != "incidents":
            raise ValidationError({"resource": "Updates are not enabled for this resource."})
        role = require_membership(organization_id, request.user.id)
        if role not in {"owner", "pilot", "admin", "tech_lead", "support"}:
            raise PermissionDenied("Your organization role cannot update incidents.")
        try:
            incident_id = str(UUID(str(request.data.get("incident_id", ""))))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValidationError({"incident_id": "A valid incident UUID is required."}) from exc
        status = str(request.data.get("status", "")).strip().lower()
        allowed_statuses = {"open", "investigating", "mitigating", "resolved", "closed"}
        if status not in allowed_statuses:
            raise ValidationError({"status": "Allowed values: open, investigating, mitigating, resolved, closed."})
        with _atomic():
            with _db_cursor() as cursor:
                cursor.execute(
                    "UPDATE public.incidents SET status = %s, "
                    "resolved_at = CASE WHEN %s IN ('resolved', 'closed') THEN COALESCE(resolved_at, now()) ELSE NULL END, "
                    "updated_at = now() "
                    "WHERE id = %s AND organization_id = %s "
                    "RETURNING id, application_id, monitoring_event_id, title, severity, status, detected_at, resolved_at, updated_at",
                    [status, status, incident_id, str(organization_id)],
                )
                row = cursor.fetchone()
                if not row:
                    return Response({"detail": "Incident not found."}, status=404)
                columns = [column[0] for column in cursor.description]
                incident = dict(zip(columns, row))
                cursor.execute(
                    "INSERT INTO public.audit_logs "
                    "(organization_id, actor_user_id, action, entity_type, entity_id, metadata) "
                    "VALUES (%s, %s, %s, %s, %s, %s::jsonb)",
                    [str(organization_id), str(request.user.id), "incident.status_changed", "incident",
                     str(incident_id), json.dumps({"status": status})],
                )
        return Response(incident)

    def post(self, request, organization_id, resource):
        if not isinstance(request.data, dict):
            raise ValidationError({"body": "A JSON object is required."})
        if resource == "tasks":
            role = require_membership(organization_id, request.user.id, write=True)
            if role not in {"owner", "pilot", "admin", "project_manager", "tech_lead"}:
                raise PermissionDenied("Your organization role cannot create project tasks.")
            try:
                project_id = str(UUID(str(request.data.get("project_id", ""))))
            except (ValueError, TypeError, AttributeError) as exc:
                raise ValidationError({"project_id": "A valid project UUID is required."}) from exc
            title = str(request.data.get("title", "")).strip()
            description = str(request.data.get("description", "")).strip()
            status = str(request.data.get("status", "todo")).strip().lower()
            priority = str(request.data.get("priority", "medium")).strip().lower()
            allowed_statuses = {"todo", "in_progress", "blocked", "done", "cancelled"}
            allowed_priorities = {"low", "medium", "high", "urgent"}
            if not title or len(title) > 240:
                raise ValidationError({"title": "title is required (max 240 characters)."})
            if status not in allowed_statuses:
                raise ValidationError({"status": "Allowed values: todo, in_progress, blocked, done, cancelled."})
            if priority not in allowed_priorities:
                raise ValidationError({"priority": "Allowed values: low, medium, high, urgent."})
            project = _query_one(
                "SELECT id FROM public.projects WHERE id = %s AND organization_id = %s",
                [project_id, str(organization_id)],
            )
            if not project:
                raise ValidationError({"project_id": "Project not found in this organization."})
            milestone_id = request.data.get("milestone_id") or None
            if milestone_id:
                try:
                    milestone_id = str(UUID(str(milestone_id)))
                except (ValueError, TypeError, AttributeError) as exc:
                    raise ValidationError({"milestone_id": "A valid milestone UUID is required."}) from exc
                milestone = _query_one(
                    "SELECT id FROM public.project_milestones "
                    "WHERE id = %s AND project_id = %s AND organization_id = %s",
                    [milestone_id, project_id, str(organization_id)],
                )
                if not milestone:
                    raise ValidationError({"milestone_id": "Milestone does not belong to this project."})
            assigned_to = request.data.get("assigned_to") or None
            if assigned_to:
                try:
                    assigned_to = str(UUID(str(assigned_to)))
                except (ValueError, TypeError, AttributeError) as exc:
                    raise ValidationError({"assigned_to": "A valid user UUID is required."}) from exc
                assignee = _query_one(
                    "SELECT user_id FROM public.organization_memberships "
                    "WHERE organization_id = %s AND user_id = %s",
                    [str(organization_id), assigned_to],
                )
                if not assignee:
                    raise ValidationError({"assigned_to": "Assignee must be a member of this organization."})
            due_at_raw = request.data.get("due_at")
            due_at = parse_datetime(str(due_at_raw)) if due_at_raw else None
            if due_at_raw and due_at is None:
                raise ValidationError({"due_at": "Use a valid ISO-8601 timestamp."})
            if due_at is not None and timezone.is_naive(due_at):
                due_at = timezone.make_aware(due_at, timezone.get_current_timezone())
            with _atomic():
                with _db_cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO public.project_tasks "
                        "(organization_id, project_id, milestone_id, title, description, status, priority, assigned_to, due_at) "
                        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) "
                        "RETURNING id, project_id, milestone_id, title, description, status, priority, assigned_to, due_at, created_at, updated_at",
                        [str(organization_id), project_id, milestone_id, title, description, status,
                         priority, assigned_to, due_at],
                    )
                    columns = [column[0] for column in cursor.description]
                    task = dict(zip(columns, cursor.fetchone()))
                    cursor.execute(
                        "INSERT INTO public.audit_logs "
                        "(organization_id, actor_user_id, action, entity_type, entity_id, metadata) "
                        "VALUES (%s, %s, %s, %s, %s, %s::jsonb)",
                        [str(organization_id), str(request.user.id), "project_task.created", "project_task",
                         str(task["id"]), json.dumps({"project_id": project_id})],
                    )
            return Response(task, status=201)
        if resource == "alert-rules":
            role = require_membership(organization_id, request.user.id, write=True)
            if role not in {"owner", "pilot", "admin", "tech_lead"}:
                raise PermissionDenied("Your organization role cannot manage alert rules.")
            name = str(request.data.get("name", "")).strip()
            resource_type = request.data.get("resource_type") or None
            severity = str(request.data.get("severity", "warning")).strip().lower()
            condition = request.data.get("condition", {})
            enabled = request.data.get("enabled", True)
            allowed_resource_types = {"server", "vm", "container", "database", "api", "application", "network", "other"}
            if not name or len(name) > 160:
                raise ValidationError({"name": "name is required (max 160 characters)."})
            if resource_type is not None and (
                not isinstance(resource_type, str) or resource_type not in allowed_resource_types
            ):
                raise ValidationError({"resource_type": "Unsupported monitoring resource type."})
            if severity not in {"info", "warning", "error", "critical"}:
                raise ValidationError({"severity": "Allowed values: info, warning, error, critical."})
            if not isinstance(condition, dict):
                raise ValidationError({"condition": "condition must be a JSON object."})
            allowed_conditions = {"event_type", "source", "title_contains", "severity_at_least"}
            if set(condition) - allowed_conditions:
                raise ValidationError({"condition": "Supported keys: event_type, source, title_contains, severity_at_least."})
            for key, value in condition.items():
                if not isinstance(value, str) or len(value) > 160:
                    raise ValidationError({"condition": f"{key} must be a string of at most 160 characters."})
            if condition.get("severity_at_least") and condition["severity_at_least"] not in SEVERITY_RANK:
                raise ValidationError({"condition": "severity_at_least must be info, warning, error or critical."})
            if not isinstance(enabled, bool):
                raise ValidationError({"enabled": "enabled must be a boolean."})
            with _atomic():
                with _db_cursor() as cursor:
                    cursor.execute(
                        "INSERT INTO public.alert_rules "
                        "(organization_id, name, resource_type, severity, condition, enabled) "
                        "VALUES (%s, %s, %s, %s, %s::jsonb, %s) "
                        "RETURNING id, name, resource_type, severity, condition, enabled, created_at",
                        [str(organization_id), name, resource_type, severity, json.dumps(condition), enabled],
                    )
                    columns = [column[0] for column in cursor.description]
                    rule = dict(zip(columns, cursor.fetchone()))
                    cursor.execute(
                        "INSERT INTO public.audit_logs "
                        "(organization_id, actor_user_id, action, entity_type, entity_id, metadata) "
                        "VALUES (%s, %s, %s, %s, %s, %s::jsonb)",
                        [str(organization_id), str(request.user.id), "alert_rule.created", "alert_rule",
                         str(rule["id"]), json.dumps({"source": "api"})],
                    )
            return Response(rule, status=201)
        if resource != "projects":
            raise ValidationError({"resource": "Creation is not enabled for this resource yet."})
        require_membership(organization_id, request.user.id, write=True)
        code = str(request.data.get("code", "")).strip()
        name = str(request.data.get("name", "")).strip()
        description = str(request.data.get("description", "")).strip()
        if not code or not name or len(code) > 40 or len(name) > 180:
            raise ValidationError({"fields": "code and name are required (max 40 and 180 characters)."})
        lifecycle_stage = str(request.data.get("lifecycle_stage", "discovery"))
        allowed_stages = {
            "request", "discovery", "analysis", "architecture", "planning", "development",
            "testing", "deployment", "hypercare", "maintenance", "improvement", "closed",
        }
        if lifecycle_stage not in allowed_stages:
            raise ValidationError({"lifecycle_stage": "Unsupported lifecycle stage."})
        try:
            with _atomic():
                with _db_cursor() as cursor:
                    cursor.execute(
                    "INSERT INTO public.projects "
                    "(organization_id, code, name, description, lifecycle_stage, created_by) "
                    "VALUES (%s, %s, %s, %s, %s, %s) "
                    "RETURNING id, code, name, description, lifecycle_stage, status, created_at",
                    [str(organization_id), code, name, description, lifecycle_stage, str(request.user.id)],
                    )
                    columns = [column[0] for column in cursor.description]
                    project = dict(zip(columns, cursor.fetchone()))
                    cursor.execute(
                        "INSERT INTO public.audit_logs "
                        "(organization_id, actor_user_id, action, entity_type, entity_id, metadata) "
                        "VALUES (%s, %s, %s, %s, %s, %s::jsonb)",
                        [str(organization_id), str(request.user.id), "project.created", "project",
                         str(project["id"]), '{"source":"api"}'],
                    )
        except IntegrityError as exc:
            raise ValidationError({"code": "A project with this code may already exist in this organization."}) from exc
        return Response(project, status=201)



SEVERITY_RANK = {"info": 0, "warning": 1, "error": 2, "critical": 3}
INCIDENT_SEVERITY = {"info": "low", "warning": "medium", "error": "high", "critical": "critical"}


def _evaluate_alert_rules(organization_id, event, resource):
    rules = _query_rows(
        "SELECT id, name, resource_type, severity, condition "
        "FROM public.alert_rules WHERE organization_id = %s AND enabled = TRUE",
        [str(organization_id)],
    )
    matching = []
    for rule in rules:
        if rule["resource_type"] and rule["resource_type"] != resource["resource_type"]:
            continue
        condition = rule["condition"] or {}
        if isinstance(condition, str):
            try:
                condition = json.loads(condition)
            except ValueError:
                continue
        if not isinstance(condition, dict):
            continue
        expected_event_type = condition.get("event_type")
        expected_source = condition.get("source")
        title_contains = condition.get("title_contains")
        minimum_severity = condition.get("severity_at_least", rule["severity"])
        if minimum_severity not in SEVERITY_RANK:
            continue
        if expected_event_type and event["event_type"] != expected_event_type:
            continue
        if expected_source and event["source"] != expected_source:
            continue
        if title_contains and str(title_contains).casefold() not in event["title"].casefold():
            continue
        if SEVERITY_RANK[event["severity"]] < SEVERITY_RANK[minimum_severity]:
            continue
        matching.append(rule)

    incident_rules = [rule for rule in matching if rule["severity"] in {"error", "critical"}]
    if not incident_rules:
        return None
    selected = max(incident_rules, key=lambda rule: SEVERITY_RANK[rule["severity"]])
    incident_title = f'[{selected["name"]}] {event["title"]}'[:240]
    with _db_cursor() as cursor:
        cursor.execute(
            "INSERT INTO public.incidents "
            "(organization_id, application_id, monitoring_event_id, title, severity, status, detected_at) "
            "VALUES (%s, %s, %s, %s, %s, 'open', %s) RETURNING id",
            [str(organization_id), resource["application_id"], str(event["id"]),
             incident_title, INCIDENT_SEVERITY[selected["severity"]], event["occurred_at"]],
        )
        incident_id = cursor.fetchone()[0]
        cursor.execute(
            "INSERT INTO public.audit_logs "
            "(organization_id, action, entity_type, entity_id, metadata) "
            "VALUES (%s, %s, %s, %s, %s::jsonb)",
            [str(organization_id), "incident.auto_created", "incident", str(incident_id),
             json.dumps({"monitoring_event_id": str(event["id"]), "alert_rule_id": str(selected["id"])})],
        )
    return str(incident_id)


class MonitoringEventIngestionView(APIView):
    """Authenticated connector endpoint for idempotent monitoring event ingestion."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def post(self, request):
        if not isinstance(request.data, dict):
            raise ValidationError({"body": "A JSON object is required."})
        expected = settings.MONITORING_INGESTION_TOKEN
        supplied = request.headers.get("X-ZirconAI-Ingestion-Key", "")
        if not expected:
            return Response({"detail": "Monitoring ingestion is not configured."}, status=503)
        if not supplied or not hmac.compare_digest(supplied, expected):
            return Response({"detail": "Invalid monitoring ingestion credential."}, status=401)

        try:
            organization_id = str(UUID(str(request.data.get("organization_id", ""))))
            resource_id = str(UUID(str(request.data.get("resource_id", ""))))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValidationError({"organization_id": "Valid organization_id and resource_id UUIDs are required."}) from exc

        event_type = str(request.data.get("event_type", "")).strip()
        title = str(request.data.get("title", "")).strip()
        severity = str(request.data.get("severity", "info")).strip().lower()
        source = str(request.data.get("source", "connector")).strip()
        deduplication_key = str(request.data.get("deduplication_key", "")).strip() or None
        if not event_type or len(event_type) > 80:
            raise ValidationError({"event_type": "event_type is required (max 80 characters)."})
        if not title or len(title) > 240:
            raise ValidationError({"title": "title is required (max 240 characters)."})
        if severity not in {"info", "warning", "error", "critical"}:
            raise ValidationError({"severity": "Allowed values: info, warning, error, critical."})
        if not source or len(source) > 120:
            raise ValidationError({"source": "source is required (max 120 characters)."})
        if deduplication_key and len(deduplication_key) > 255:
            raise ValidationError({"deduplication_key": "Maximum length is 255 characters."})

        occurred_at_raw = request.data.get("occurred_at")
        occurred_at = parse_datetime(str(occurred_at_raw)) if occurred_at_raw else timezone.now()
        if occurred_at is None:
            raise ValidationError({"occurred_at": "Use a valid ISO-8601 timestamp."})
        if timezone.is_naive(occurred_at):
            occurred_at = timezone.make_aware(occurred_at, timezone.get_current_timezone())

        details = request.data.get("details", {})
        try:
            details_json = json.dumps(details)
        except (TypeError, ValueError) as exc:
            raise ValidationError({"details": "details must be valid JSON data."}) from exc

        resource = _query_one(
            "SELECT id, application_id, resource_type FROM public.monitoring_resources "
            "WHERE id = %s AND organization_id = %s AND enabled = TRUE",
            [resource_id, organization_id],
        )
        if not resource:
            raise ValidationError({"resource_id": "No enabled monitoring resource matches this organization."})

        with _atomic():
            with _db_cursor() as cursor:
                cursor.execute(
                    "INSERT INTO public.monitoring_events "
                    "(organization_id, resource_id, event_type, severity, title, details, source, occurred_at, deduplication_key) "
                    "VALUES (%s, %s, %s, %s, %s, %s::jsonb, %s, %s, %s) "
                    "ON CONFLICT (organization_id, deduplication_key) "
                    "WHERE deduplication_key IS NOT NULL "
                    "DO UPDATE SET received_at = now() "
                    "RETURNING id, organization_id, resource_id, event_type, severity, title, source, occurred_at, received_at, (xmax = 0) AS inserted",
                    [organization_id, resource_id, event_type, severity, title, details_json,
                     source, occurred_at, deduplication_key],
                )
                columns = [column[0] for column in cursor.description]
                event = dict(zip(columns, cursor.fetchone()))
                cursor.execute(
                    "UPDATE public.monitoring_resources "
                    "SET last_seen_at = GREATEST(COALESCE(last_seen_at, %s), %s), updated_at = now() "
                    "WHERE id = %s AND organization_id = %s",
                    [occurred_at, occurred_at, resource_id, organization_id],
                )
            inserted = bool(event.pop("inserted"))
            incident_id = _evaluate_alert_rules(
                organization_id,
                event,
                {"application_id": resource[1], "resource_type": resource[2]},
            ) if inserted else None
        event["incident_id"] = incident_id
        return Response(event, status=201 if inserted else 200)
