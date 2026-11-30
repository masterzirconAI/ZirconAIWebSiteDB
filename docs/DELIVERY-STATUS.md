# Delivery Status

## Completed and verified
- Supabase project `unygwjayhkutkuciethp` confirmed active in eu-west-1.
- 20 core public tables created across tenant core, project lifecycle, CRM, support, monitoring, maintenance and governed AI operations; an additional platform-pilot access-control table is present.
- RLS is enabled on the public application tables. Membership-based SELECT policies are present; authenticated direct SQL grants are read-only and anonymous access is revoked.
- Six core schema/index migrations plus the platform-pilot RLS/index hardening migration applied.
- Django foundation, health endpoint, Dockerfile and GitHub Actions workflow are in the feature branch.
- Supabase asymmetric JWT validation, authenticated current-user endpoint, organization discovery, tenant-scoped collection reads and project creation endpoint added.
- Tenant APIs perform explicit membership checks using the verified token subject; project creation is restricted by membership role and writes an audit record transactionally.

## Security and quality findings
- Latest Supabase Security Advisor reports: missing SELECT policy on `platform_pilots` (now remediated by migration), and leaked-password protection disabled in Supabase Auth (requires enabling in Auth settings).
- Latest Performance Advisor reports one missing index on `platform_pilots.created_by` (now remediated by migration). Remaining unused-index notices are informational on an empty/new database and should be re-evaluated after workload.
- A final advisor rerun and successful CI/runtime integration tests are still required; no claim of production readiness is made.

## Remaining before production
- Application writes and complete role-based authorization workflows; other collection APIs are read-only.
- Monitoring ingestion credentials, event deduplication, metric storage, alert evaluation and background workers.
- Victor provider adapters, tool permissions, cost controls, audit trail and human approval execution.
- Pilot and client portal frontend, CRM screens, project lifecycle UI and Foundation Studio dashboards.
- Automated RLS policy tests, runtime integration tests, pinned dependency lockfile and successful CI run.
- OVH deployment entry point, runtime version, multisite, DNS/TLS, environment variables and SSH installation require account-side configuration and verification.
- Provision production secrets, backups, observability and deployment pipeline.
- Create the first ZirconAI organization and bootstrap the first Pilot account securely through Supabase Auth; no fixed password is seeded.

## Security boundaries
- No Supabase secret/service-role key is stored in Git or exposed to the frontend.
- JWT validation restricts accepted algorithms to ES256/RS256 and checks issuer, audience and required claims.
- Authorization roles come from `organization_memberships`, never JWT `user_metadata`.
- The Django backend's database credential must remain server-side. Every tenant-scoped query must keep its explicit membership check because privileged database connections may bypass RLS.
- No production deployment or live user bootstrap has been performed.
