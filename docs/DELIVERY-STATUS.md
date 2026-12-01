# Delivery Status

## Delivered and applied to Supabase
- Target project `unygwjayhkutkuciethp` active in eu-west-1.
- Core tenant, delivery, CRM, support, maintenance, monitoring and governed-AI schema.
- RLS enabled, anonymous access revoked and authenticated direct SQL grants read-only.
- Foreign-key index hardening and platform-pilot registry RLS/index hardening.
- Monitoring event deduplication index applied: unique per organization when a connector supplies a deduplication key.
- Latest Supabase Security Advisor: one remaining warning — leaked-password protection disabled in Supabase Auth.
- Latest Performance Advisor: no missing foreign-key index warnings; unused-index notices are informational on the empty/new schema.

## Backend delivered in feature branch
- Supabase asymmetric JWT verification, health and identity endpoints.
- Organization discovery and tenant-scoped read APIs.
- Read APIs for projects, applications, incidents, service requests, maintenance plans, CRM contacts/opportunities, monitoring events, tasks, milestones, deliverables, decisions, approval requests, alert rules and governed AI execution/approval records.
- AI governance and alert-rule data are restricted to owner, pilot, admin and tech_lead organization roles.
- Project creation is role-gated and writes an audit event transactionally.
- Alert-rule creation is role-gated, validates a strict condition schema and writes an audit event.
- Monitoring connector ingestion is protected by a server-side shared secret, validates organization/resource ownership, supports idempotent retries and updates resource last-seen.
- Alert-rule evaluation supports event_type, source, title_contains and severity_at_least. Matching error/critical rules create incidents and audit entries in the same transaction.
- Incident lifecycle transitions (open, investigating, mitigating, resolved, closed) are role-gated and transactionally audited.
- Human approval/rejection of pending Victor AI actions is restricted to owner, pilot, admin and tech_lead roles; decisions are audited and never execute the proposed action.

## Frontend delivered in feature branch
- Next.js application aligned with the existing mainline frontend.
- Supabase sign-in/sign-up and authenticated dashboard.
- Tenant-aware dashboard and views for project lifecycle, CRM, monitoring, service, maintenance, alert rules and AI governance data.
- Role-gated project creation and alert-rule creation forms.
- Incident status controls for support and privileged roles.
- Next.js API proxy allow-lists collection reads, project/alert-rule creation and incident status updates; it forwards the caller's bearer token and holds no database secret.

## CI / verification
- A Django test workflow completed successfully on an earlier commit after monitoring ingestion, alert evaluation and alert-rule tests were added.
- A Next.js type-check and production build completed successfully on an earlier commit after restoring the Next.js dependency graph.
- Newer incident lifecycle changes and cleanup commits have triggered fresh CI runs; validate the latest branch head before merging.
- Supabase EXPLAIN confirmed the monitoring ingestion upsert uses the intended partial unique index.

- Docker/Compose packaging, Next.js standalone image, backend static collection, Nginx reverse proxy and OVH VPS deployment guide prepared for `platform.zirconai.fr`; no VPS deployment performed.\n\n## Remaining before production
- Monitoring connector secret must be provisioned and rotated in backend hosting secrets; per-resource credential management is a future hardening step.
- Notification delivery, background workers, event retention and alert escalation schedules.
- Full CRUD for tasks, milestones, deliverables, decisions, CRM, service requests and maintenance.
- Victor model provider adapters, model routing, tool permissions, cost controls, audit trail and human approval execution.
- Complete Pilot Control Center, tenant onboarding and secure Pilot provisioning.
- Automated tenant-isolation/RLS integration tests, JWT key-rotation tests and browser end-to-end tests.
- Enable leaked-password protection in Supabase Auth.
- OVH deployment, backend/frontend runtime configuration, secrets, DNS/TLS, backups, logs, metrics and rollback.
- Review and merge PR #7 only after the latest CI checks pass.

## Production status
The schema and the initial backend/frontend feature set are implemented, but the platform is not yet production-ready and has not been deployed to OVH or exposed to live users.
