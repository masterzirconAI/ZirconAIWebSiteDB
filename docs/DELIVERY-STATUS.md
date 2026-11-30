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

## Frontend progress (feature/zirconai-frontend-supabase)
- Next.js 15 / React 19 frontend includes the public landing page, Supabase email/password sign-up and sign-in, session middleware, protected dashboard and sign-out.
- Dashboard exposes navigation to the project workspace and all seven other operational workspaces: applications, incidents, service requests, tasks, CRM contacts, monitoring events and maintenance plans.
- Project workspace includes organization-scoped read-only listing, search and status filtering. The other workspaces use the same authenticated, organization-scoped read-only API pattern.
- Login redirect validates the local destination to prevent an external redirect.
- Frontend CI and Django CI passed on earlier commits. The latest UI commits have not yet produced a confirmed CI status; rerun/verify CI before merging.
- Frontend currently shows at most 100 records per collection; pagination, CRUD, detail views, role management, invitations and billing remain outstanding.

## Database write-access decision
- Current live grants on the eight operational collections are SELECT-only, and the live RLS policies are SELECT-only. This is intentional and prevents the UI from making unsupported writes.
- Do not enable INSERT/UPDATE/DELETE or expose CRUD controls until the role-to-action matrix is agreed, matching RLS policies are reviewed, and backend/API tests verify tenant isolation and privilege boundaries.

## Authorization design progress
- Added `docs/ROLE-PERMISSIONS.md` as a proposed role/action matrix for the ten role values already permitted by the live membership constraint.
- The matrix explicitly keeps Pilot access scoped and audited, prevents hard deletes, protects the last owner, and requires organization-safe relationship checks and field allowlists.
- No write grants, RLS write policies, memberships or production records were changed. The matrix remains a proposal awaiting product approval and integration tests.
- Verified live `organization_memberships` currently contains no rows; real membership-based role tests and end-to-end workspace tests therefore remain blocked until a controlled Pilot/Owner bootstrap is performed.
- Corrected the task workspace date field to match the live schema (`project_tasks.due_at`).
- Latest CI status cannot be confirmed through the available GitHub status/run lookup for the newest commits; prior successful runs do not validate the current head.

## Backend API security tests
- Expanded Django endpoint tests to cover verified-user token forwarding, user-scoped membership lookup, missing Supabase configuration, invalid organization UUIDs, RLS-denied upstream responses, unexpected upstream payloads, and rejection of write methods on read-only collection endpoints.
- Tests are committed but have not yet been confirmed green in GitHub Actions on the current branch head.

## Security boundaries
- No Supabase secret/service-role key is stored in Git or exposed to the frontend.
- API JWT validation uses the project's JWKS endpoint and restricts accepted algorithms to ES256/RS256.
- Only verified token subject identifies the user; authorization roles must come from `organization_memberships`, never `user_metadata`.
- Authenticated SQL grants are read-only. All business writes must go through a privileged backend with explicit tenant checks.
- No production deployment or live user bootstrap has been performed.

## Pilot Control Center frontend progress
- Added `/dashboard/pilot`, a read-only Next.js platform overview that calls the protected Django Pilot endpoint through the backend proxy.
- Dashboard navigation displays the Pilot link only when the protected endpoint confirms access. Django's platform_pilots registry remains the actual authorization boundary.
- Added the Pilot overview endpoint to the frontend proxy allowlist and enabled frontend CI on this feature branch.
- The frontend depends on the backend endpoint and `platform_pilots` migration from the secure-bootstrap branch/PR #3. Merge backend prerequisites before integrating this UI branch.
- No production migration, Pilot account, organization lifecycle mutation or membership change was performed.
- CI for this branch must pass before merge; prior CI runs do not validate this new UI.
