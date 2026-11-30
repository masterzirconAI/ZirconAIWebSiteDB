# ZirconAI Platform API

All endpoints are rooted at `/api/v1`. Send a Supabase access token as `Authorization: Bearer <access_token>`.

## Identity
- `GET /me/`: returns the verified Supabase subject and email.
- `GET /health/`: service/database health probe.

## Organization resources
All resource routes require active membership in the path organization. The API checks `organization_memberships` on every request; roles are never read from JWT user metadata.

- `GET /organizations/{organization_id}/projects/`
- `GET /organizations/{organization_id}/applications/`
- `GET /organizations/{organization_id}/incidents/`
- `GET /organizations/{organization_id}/service-requests/`
- `GET /organizations/{organization_id}/maintenance-plans/`
- `GET /organizations/{organization_id}/crm-contacts/`
- `GET /organizations/{organization_id}/crm-opportunities/`
- `GET /organizations/{organization_id}/monitoring-events/`

List endpoints accept `limit` (1–100, default 50) and `offset` (default 0). The organization ID is always bound as a SQL parameter and the selected table/columns are fixed in server code.

## Project creation
- `POST /organizations/{organization_id}/projects/`
- Required JSON: `{"code":"PRJ-001","name":"Project name"}`
- Optional: `description`, `lifecycle_stage`
- Allowed roles: owner, pilot, admin, project_manager, tech_lead.
- Creation writes an audit event in the same database transaction.

## Current limitations
The current API tranche is intentionally read-only for listed resources except project creation. Application writes, CRM mutations, task/workflow endpoints, monitoring ingestion, alert evaluation, and support ticket transitions are not yet exposed. Deploying with a service-role database credential requires keeping it exclusively server-side and preserving the explicit membership checks on every query and mutation. JWT verification currently uses the project's asymmetric JWKS endpoint; configure asymmetric JWT signing in Supabase Auth.
