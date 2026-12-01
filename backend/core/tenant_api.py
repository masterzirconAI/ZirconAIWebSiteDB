from django.db import IntegrityError, connection, transaction
from rest_framework.exceptions import PermissionDenied, ValidationError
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
}


def _query_rows(query, params):
    with connection.cursor() as cursor:
        cursor.execute(query, params)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]


def _query_one(query, params):
    with connection.cursor() as cursor:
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
        require_membership(organization_id, request.user.id)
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

    def post(self, request, organization_id, resource):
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
            with transaction.atomic():
                with connection.cursor() as cursor:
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
