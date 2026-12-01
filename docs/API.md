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

List endpoints accept `limit` (1–100, default 50) and `offset` (default 0). Responses contain `items`, `limit` and `offset`. The organization ID is bound as a SQL parameter and table/column projections are fixed in server code.

The AI execution and approval collections are restricted to organization roles `owner`, `pilot`, `admin` and `tech_lead`. Other members receive HTTP 403. These endpoints are read-only; they do not execute or approve proposed actions.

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
