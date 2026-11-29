# Delivery Status

## Completed and verified
- Supabase project `unygwjayhkutkuciethp` confirmed active in eu-west-1.
- 20 public tables created across tenant core, project lifecycle, CRM, support, monitoring, maintenance and governed AI operations.
- RLS enabled on all 20 tables; authenticated users have read-only grants, anonymous access revoked.
- Three Supabase migrations applied: core foundation, delivery/CRM/AI modules, and foreign-key indexes.
- Supabase security advisor: no findings at verification time.
- Django foundation, health endpoint, container definition and CI workflow committed in the feature branch.
- Supabase JWT verification and current-user identity endpoint added to the feature branch.

## Remaining before production
- Complete CRUD APIs with tenant-membership authorization on every query and mutation.
- Monitoring ingestion credentials, event deduplication, metric storage, alert evaluation and background workers.
- Victor provider adapters, tool permissions, cost controls, audit trail and human approval execution.
- Pilot and client portal frontend, CRM screens, project lifecycle UI and Foundation Studio dashboards.
- Automated RLS tests, API integration tests against a staging environment, dependency lockfile and successful CI run.
- Provision hosting, production secrets, DNS/TLS, backups, observability and deployment pipeline.
- Create the first ZirconAI organization and bootstrap the first Pilot account securely through Supabase Auth; no fixed password is seeded.

## Security boundaries
- No Supabase secret/service-role key is stored in Git or exposed to the frontend.
- The API accepts asymmetric Supabase JWTs through the project's JWKS endpoint. Only the verified token subject identifies the user.
- Application authorization must use `organization_memberships`; never trust `user_metadata` for roles.
- No production deployment or live user bootstrap has been performed.
