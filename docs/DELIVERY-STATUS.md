# Delivery Status

## Delivered
- Supabase project `unygwjayhkutkuciethp` active in eu-west-1.
- 20 core public tables for tenant, project lifecycle, CRM, support, maintenance, monitoring and governed AI operations, plus the platform-pilot registry.
- RLS enabled on the application tables; anonymous database access revoked; authenticated direct SQL grants read-only.
- Eight Supabase migrations recorded, including schema, indexes, platform-pilot registry and its RLS/index hardening.
- Django API with Supabase asymmetric JWT verification, health and identity endpoints, organization discovery, tenant-scoped collection reads and role-gated project creation.
- React + TypeScript Control Center with Supabase email/password sign-in, organization switcher, project view/create and operational collection views.
- GitHub Actions pipeline for backend checks/tests across Python 3.10–3.13 and frontend TypeScript/Vite production build.
- CI run for commit `6b69a4bf7662641d5bfec98623e1cfff5dbeba16` completed successfully for all backend matrix jobs and frontend build. A newer run is validating the latest small documentation/type refinements.

## Security / configuration actions still required
- Supabase Security Advisor currently reports leaked-password protection disabled. Enable it in Supabase Auth password security settings: https://supabase.com/docs/guides/auth/password-security#password-strength-and-leaked-password-protection
- Performance Advisor's remaining unused-index notices are informational on a new/empty database; reassess after real workload.
- Configure production database credentials and secrets only in backend hosting environment variables. Never expose database or service-role credentials to the browser.
- JWT validation uses asymmetric JWKS verification and accepts ES256/RS256. Configure Supabase Auth accordingly.
- Because the backend database connection may bypass RLS, every tenant-scoped backend query/mutation must keep its explicit membership check against `organization_memberships`.

## Remaining before production
- Full lifecycle CRUD for milestones, tasks, deliverables, decisions, CRM, support and maintenance.
- Monitoring ingestion credentials, event deduplication, metrics storage, alert evaluation and background workers.
- Victor provider adapters, model routing, tool permissions, cost controls, audit trail and human approval execution.
- Complete Pilot Control Center and Client Portal workflows, plus Foundation Studio dashboards and admin screens.
- RLS/tenant-isolation integration tests, JWT key-rotation tests and end-to-end browser tests.
- OVH deployment configuration, environment variables, runtime verification, DNS/TLS, backups, logs, metrics and rollback.
- Securely provision the first ZirconAI organization and Pilot account through Supabase Auth; no default password is seeded.
- Review and merge the current GitHub pull request after checking the final CI result.

## Production status
The schema, API tranche and initial frontend are implemented, but the platform is not yet production-ready and has not been deployed to OVH or exposed to live users.
