# Delivery Status

## Delivered and applied to Supabase
- Target project `unygwjayhkutkuciethp` active in eu-west-1.
- Core tenant, delivery, CRM, support, maintenance, monitoring and governed-AI schema.
- RLS enabled, anonymous access revoked and authenticated direct SQL grants read-only.
- Foreign-key index hardening and platform-pilot registry RLS/index hardening.
- Monitoring event deduplication index applied: unique per organization when a connector supplies a deduplication key.
- Latest Supabase Security Advisor: one remaining warning — leaked-password protection disabled in Supabase Auth.
- Latest Performance Advisor: no missing foreign-key index warnings; unused-index notices are informational on the empty/new schema.

## Backend delivered
- Supabase asymmetric JWT verification, health and identity endpoints.
- Organization discovery and tenant-scoped read APIs for projects, applications, incidents, service requests, maintenance, CRM, monitoring, tasks, milestones, deliverables, decisions, approval requests, alert rules and governed AI operations.
- Project and task creation, task status/priority updates and alert-rule creation are role-gated and transactionally audited.
- Monitoring connector ingestion is protected by a server-side shared secret, validates organization/resource ownership, supports idempotent retries and updates resource last-seen.
- Alert-rule evaluation supports event_type, source, title_contains and severity_at_least. Matching error/critical rules create incidents and audit entries in the same transaction.
- Incident lifecycle transitions (open, investigating, mitigating, resolved, closed) are role-gated and transactionally audited.
- Human approval/rejection of pending Victor AI proposals is restricted to owner, pilot, admin and tech_lead roles; decisions are audited and never execute the proposed action.
- Secure `provision_pilot` Django management command validates an existing email-confirmed Supabase Auth user and provisions the initial organization owner and Pilot registry without setting a password.

## Frontend delivered
- Next.js application aligned with the existing mainline frontend.
- Supabase sign-in/sign-up and authenticated dashboard.
- Tenant-aware views for project lifecycle, CRM, monitoring, service, maintenance, alert rules and AI governance data.
- Role-gated project, task and alert-rule creation forms, plus task status controls.
- Incident status controls for support and privileged roles.
- Human approve/reject queue for pending Victor AI proposals.
- Client portal Victor chat page with tenant-scoped Django API, authenticated Next.js proxy, and server-side OpenAI-compatible model-router adapter.
- Victor provider configuration is backend-only (`VICTOR_AI_BASE_URL`, `VICTOR_AI_API_KEY`, `VICTOR_AI_MODEL`); missing configuration is reported as HTTP 503 rather than silently faking an answer.
- Victor chat is advisory-only: no database retrieval, tool execution, or direct action execution is exposed by this first provider adapter; proposed operations remain subject to the separate human-approval workflow.
- Next.js API proxy allow-lists tenant collection reads, project/task/rule creation, task and incident updates, Victor approval decisions, and the organization-scoped Victor chat route. It forwards the caller's bearer token and holds no database secret.

## Deployment preparation
- Backend Docker image with Gunicorn, non-root runtime user, static collection and healthcheck.
- Next.js standalone Docker image.
- Docker Compose stack keeps Django internal and binds Next.js only to localhost.
- Nginx reverse-proxy template for `platform.zirconai.fr`.
- OVH VPS deployment guide and environment template created.
- No VPS, DNS record, TLS certificate or production secret has been configured from this session.

## CI / verification
- Backend: 15 Django tests passed; Django system check passed.
- Cross-version backend CI: system checks and tests passed on Python 3.10, 3.11, 3.12 and 3.13.
- Frontend CI: TypeScript check and Next.js production build passed.
- Container CI: Compose configuration validation and both image builds passed on the earlier deployment-package revision; a fresh build for the task-management changes is queued.
- Supabase EXPLAIN confirmed monitoring event upsert uses the intended partial unique index.

## Remaining before production
- Provision and rotate the monitoring connector secret in backend hosting; per-resource credential management is future hardening.
- Notification delivery, background workers, event retention and alert escalation schedules.
- Remaining lifecycle CRUD: task assignment/due-date edits, milestone/deliverable/decision management, CRM, service requests and maintenance workflows.
- HIF-native multi-provider orchestration, model routing/failover policy, tool permissions, cost controls and actual approved-action execution. Current Victor adapter supports one configured OpenAI-compatible router endpoint only.
- Execute `provision_pilot` after creating and confirming the first Supabase Auth user; finish the Pilot Control Center UI and tenant self-service onboarding.
- Automated tenant-isolation/RLS integration tests, JWT key-rotation tests and browser end-to-end tests.
- Enable leaked-password protection in Supabase Auth.
- Configure OVH VPS, DNS/TLS, backups, logs, metrics, monitoring and rollback.
- Run the full PR CI after the Victor additions, review the results and merge PR #7 only after all checks pass.

## Production status
The schema, initial backend, Control Center and deployment packaging are implemented, but the platform is not yet production-ready and has not been deployed to OVH or exposed to live users.
