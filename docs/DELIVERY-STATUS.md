# Delivery Status

## Completed and verified
- Supabase project `unygwjayhkutkuciethp` confirmed active in eu-west-1.
- 20 public tables created across tenant core, project lifecycle, CRM, support, monitoring, maintenance and governed AI operations.
- RLS enabled on all 20 tables; anonymous access revoked; authenticated grants are read-only.
- Six Supabase migrations applied and recorded, including core schema, delivery/CRM/AI modules and index tuning.
- Supabase Security Advisor: no findings at the latest check.
- Django foundation, health endpoint, Dockerfile and GitHub Actions workflow are in the feature branch.
- Supabase asymmetric JWT validation, authenticated current-user endpoint, RLS-scoped organization listing and eight tenant-scoped read-only collection endpoints added. Requests forward the verified user's JWT to PostgREST and rely on RLS; no service-role key is used.

## Remaining before production
- Write APIs and complete role-based authorization workflows; current project/application/CRM/support/monitoring/maintenance collection APIs are read-only and RLS-scoped.
- Monitoring ingestion credentials, event deduplication, metric storage, alert evaluation and background workers.
- Victor provider adapters, tool permissions, cost controls, audit trail and human approval execution.
- Pilot and client portal frontend, CRM screens, project lifecycle UI and Foundation Studio dashboards.
- Automated RLS policy tests, runtime integration tests, pinned dependency lockfile and successful CI run.
- OVH Cloud Web deployment entry point (`server.py`), static-assets target (`public/static`) and deployment runbook added to the branch; actual OVH runtime version, multisite, DNS/TLS, environment variables and SSH installation still require account-side configuration.
- Provision production secrets, backups, observability and deployment pipeline.
- Create the first ZirconAI organization and bootstrap the first Pilot account securely through Supabase Auth; no fixed password is seeded.

## Security boundaries
- No Supabase secret/service-role key is stored in Git or exposed to the frontend.
- API JWT validation uses the project's JWKS endpoint and restricts accepted algorithms to ES256/RS256.
- Only verified token subject identifies the user; authorization roles must come from `organization_memberships`, never `user_metadata`.
- Authenticated SQL grants are read-only. All business writes must go through a privileged backend with explicit tenant checks.
- No production deployment or live user bootstrap has been performed.
