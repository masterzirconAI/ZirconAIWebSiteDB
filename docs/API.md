# ZirconAI Platform API

All endpoints are rooted at `/api/v1`. Send a Supabase access token as `Authorization: Bearer <access_token>`.

## Identity and tenant discovery
- `GET /health/`: service/database health probe.
- `GET /me/`: returns the verified Supabase subject and email.
- `GET /organizations/`: lists only active organizations in which the authenticated user has a membership.

## Tenant-scoped collections
All collection routes require active membership in the path organization. The API checks `organization_memberships` on every request; roles are never read from JWT user metadata.

- `GET /organizations/{organization_id}/projects/`
- `GET /organizations/{organization_id}/applications/`
- `GET /organizations/{organization_id}/incidents/`
- `GET /organizations/{organization_id}/service-requests/`
- `GET /organizations/{organization_id}/maintenance-plans/`
- `GET /organizations/{organization_id}/crm-contacts/`
- `GET /organizations/{organization_id}/crm-opportunities/`
- `GET /organizations/{organization_id}/monitoring-events/`
- `GET /organizations/{organization_id}/tasks/`
- `GET /organizations/{organization_id}/milestones/`
- `GET /organizations/{organization_id}/deliverables/`
- `GET /organizations/{organization_id}/decisions/`
- `GET /organizations/{organization_id}/approval-requests/`
- `GET /organizations/{organization_id}/ai-agent-runs/`
- `GET /organizations/{organization_id}/ai-approval-requests/`
- `GET /organizations/{organization_id}/alert-rules/`

List endpoints accept `limit` (1–100, default 50) and `offset` (default 0). Responses contain `items`, `limit` and `offset`. The organization ID is bound as a SQL parameter and table/column projections are fixed in server code.

The AI execution and approval collections are restricted to organization roles `owner`, `pilot`, `admin` and `tech_lead`. Other members receive HTTP 403. These endpoints are read-only; they do not execute or approve proposed actions.

## Project tasks
- `POST /organizations/{organization_id}/tasks/` creates a task for a project in the same organization. Required: `project_id`, `title`; optional: `description`, `milestone_id`, `assigned_to`, `due_at`, `status`, `priority`.
- `PATCH /organizations/{organization_id}/tasks/` updates `status` and/or `priority` for a task in the organization. Required: `task_id` and at least one of `status` or `priority`.
- Allowed roles: `owner`, `pilot`, `admin`, `project_manager`, `tech_lead`. Assignees must be members of the organization and milestones must belong to the selected project.
- Statuses: `todo`, `in_progress`, `blocked`, `done`, `cancelled`. Priorities: `low`, `medium`, `high`, `urgent`. Changes are audited.

## Human approval for Victor AI
- `PATCH /organizations/{organization_id}/ai-approval-requests/` with `approval_id`, `status` (`approved` or `rejected`) and optional `decision_reason`.
- Allowed roles: `owner`, `pilot`, `admin`, `tech_lead`.
- Only pending requests can be decided; the decision and audit entry are transactional.
- This endpoint records a human decision only; it does not execute the proposed action.

## Incident lifecycle
- `PATCH /organizations/{organization_id}/incidents/`
- `PATCH /organizations/{organization_id}/ai-approval-requests/`
- JSON: `{"incident_id":"<uuid>","status":"investigating"}`.
- Allowed statuses: `open`, `investigating`, `mitigating`, `resolved`, `closed`.
- Allowed roles: `owner`, `pilot`, `admin`, `tech_lead`, `support`.
- The status transition and audit log are committed in one transaction. Resolving/closing sets `resolved_at`; reopening clears it.

## Alert rules
- `POST /organizations/{organization_id}/alert-rules/`
- Allowed roles: `owner`, `pilot`, `admin`, `tech_lead`.
- Required: `name`, `severity`; optional `resource_type`, `condition`, `enabled`.
- `condition` supports only `event_type`, `source`, `title_contains`, `severity_at_least`.
- Rule creation is audited. Matching enabled rules with severity `error` or `critical` can create an incident during event ingestion.

## Monitoring connector ingestion
- `POST /monitoring/ingest/`
- Header: `X-ZirconAI-Ingestion-Key: <MONITORING_INGESTION_TOKEN>`
- Required JSON: `organization_id`, `resource_id`, `event_type`, `title`
- Optional JSON: `severity` (info, warning, error, critical), `source`, `details`, `occurred_at` (ISO-8601), `deduplication_key`.
- The resource must exist, be enabled and belong to the supplied organization.
- A per-environment shared connector secret is compared in constant time and must remain server-side. Do not send it to browsers or commit it to Git.
- A unique partial index on (organization_id, deduplication_key) makes connector retries idempotent when a key is supplied. The resource last-seen timestamp is updated in the same transaction.
- Enabled alert rules are evaluated against the event resource type and the supported JSONB condition keys: `event_type`, `source`, `title_contains`, `severity_at_least`. The default threshold is the rule severity. A matching `error` or `critical` rule creates an incident and an audit log in the same transaction; `info` and `warning` rules do not create incidents.
- Returns 201 for a newly inserted event and 200 when a duplicate event is received.

Example payload:

```json
{
  "organization_id": "22222222-2222-4222-8222-222222222222",
  "resource_id": "33333333-3333-4333-8333-333333333333",
  "event_type": "heartbeat",
  "severity": "info",
  "title": "Connector heartbeat",
  "source": "sap-link-monitor",
  "details": { "status": "ok" },
  "deduplication_key": "heartbeat-2026-12-01T08:00:00Z"
}
```

## Project creation
- `POST /organizations/{organization_id}/projects/`
- Required JSON: `{"code":"PRJ-001","name":"Project name"}`
- Optional: `description`, `lifecycle_stage`
- Allowed roles: `owner`, `pilot`, `admin`, `project_manager`, `tech_lead`.
- Allowed lifecycle stages: request, discovery, analysis, architecture, planning, development, testing, deployment, hypercare, maintenance, improvement, closed.
- Creation writes an audit event in the same database transaction. Duplicate project codes return a validation response.

## Database security model
The Django API validates the Supabase access token with the project's asymmetric JWKS endpoint. It then uses the server-side database connection and performs an explicit membership lookup before every tenant-scoped read or write. The database connection must be a backend-only credential; never expose it to browsers. Since a privileged database connection can bypass RLS, the explicit membership check is a critical security boundary and must be retained for every future endpoint. The authenticated Supabase SQL role has read-only grants for direct client access; no service-role key is sent to the frontend.

The Next.js API proxy exposes only the allow-listed GET collection routes and the project-creation POST route. It forwards the caller's bearer token and does not add database credentials.

## Current limitations
The current API tranche is read-only for all collections except project creation. Application writes, CRM mutations, task status transitions, milestone updates, deliverable approvals, monitoring ingestion, alert evaluation, and support ticket transitions are not yet exposed. Configure asymmetric JWT signing in Supabase Auth and keep all database credentials in server-side environment secrets only.

## Victor AI chat
- `POST /organizations/{organization_id}/victor/chat/`
- Requires a valid Supabase access token and active organization membership.
- JSON: `{"messages":[{"role":"user","content":"..."}]}`; accepts up to 20 user/assistant messages, with 8,000 characters maximum per message. The last message must be from the user; clients cannot supply system/developer roles.
- The default provider is OpenRouter (`https://openrouter.ai/api/v1`) with OpenRouter Free Router (`openrouter/free`) as the primary model. It dynamically selects an available free model, which may include Qwen when a free Qwen endpoint is available. All configured OpenRouter model IDs are validated to end in `:free`; the backend rejects paid model IDs. The backend sends the conversation to `{VICTOR_AI_BASE_URL}/chat/completions`, using server-only `VICTOR_AI_API_KEY`. Create a free key at https://openrouter.ai/keys and set it only in the backend environment. Provider credentials are never sent to the browser.
- Missing provider configuration returns 503; upstream failures return a generic 502 without leaking provider response bodies.
- Victor is an advisory assistant. This chat endpoint does not expose tools, tenant database queries, or action execution. Any operational proposal must use the separate audited human-approval workflow.
- The app enforces a 40-request-per-day and 15-request-per-minute application limits for the free provider key to stay below OpenRouter Free variants’ 50 requests/day allowance. OpenRouter documents 20 requests/minute and 50/day for free variants; any explicitly configured fallback model IDs must either end in `:free` or be the official `openrouter/free` dynamic router, because paid fallbacks would incur charges. Never prefix secrets with `NEXT_PUBLIC_`.
