# Supabase Database

- Project ref: `unygwjayhkutkuciethp`
- Region: `eu-west-1`
- PostgreSQL: 17
- Deployed tables: 20, all with RLS enabled.

## Domains
- Tenant core: organizations, organization_memberships.
- Delivery: projects, project_milestones, project_tasks, project_deliverables, project_decisions, approval_requests.
- Portfolio and operations: applications, monitoring_resources, monitoring_events, alert_rules, incidents, audit_logs.
- Commercial and service: crm_contacts, crm_opportunities, service_requests, maintenance_plans.
- AI governance: ai_agent_runs, ai_approval_requests.

## Access model
Anonymous access is revoked. Authenticated SQL grants are read-only and policies restrict rows to organization members. Business writes are reserved for the trusted backend and must perform explicit membership and role checks. Do not grant browser clients service-role access.

## Migration history
Six migrations were applied and verified through the Supabase management connector. Their matching SQL files are maintained under `supabase/migrations/`. Always inspect remote migration history before deploying additional migrations.

## Verification
The Supabase Security Advisor returned no findings in the latest check. Performance checks no longer report unindexed foreign keys or duplicate indexes; unused-index notices are expected before production workload exists.
