# ZirconAI Platform — Architecture Overview

## Product domains
- Pilot Control Center: internal administration and operations.
- Client Portal: tenant-scoped project, application, delivery and support access.
- Project Lifecycle: request, discovery, analysis, architecture, planning, development, testing, deployment, hypercare, maintenance and continuous improvement.
- SaaS & Application Portfolio: ownership, environments, releases and dependencies.
- CRM and Service Management: contacts, opportunities, incidents, service requests and maintenance plans.
- ZirconAI Foundation Studio: infrastructure/application monitoring, events, alerts, anomalies and incidents.
- Victor AI: governed orchestration of specialist agents with budgets, auditability and human approval gates.

## Implemented foundation
- Django REST backend with health endpoint.
- Supabase Auth asymmetric JWT validation through JWKS, current-user endpoint, organization listing and tenant-scoped read-only collection APIs for projects, applications, incidents, support requests, tasks, CRM contacts, monitoring events and maintenance plans.
- Supabase PostgreSQL multi-tenant schema with 20 RLS-enabled tables.
- Read-only authenticated SQL grants; privileged writes must go through backend services.

## Remaining implementation
- Tenant-aware CRUD APIs and centralized permission services.
- Monitoring ingestion, metrics, alert evaluation, background workers and anomaly detection.
- Victor provider adapters, model routing, token/cost controls, action execution and approval workflow.
- Pilot/Client frontend, project and CRM screens, Foundation Studio dashboards.
- Integration tests, production deployment pipeline, hosting, backups and observability.

## Security boundary
The browser never receives service-role/database secrets. Every tenant-scoped operation must verify membership and role in the backend. AI-generated actions that affect production require explicit human approval.
