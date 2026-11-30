# ZirconAI Delivery Status

## Integrated on main

- Supabase project `unygwjayhkutkuciethp` is active in `eu-west-1`.
- Core multi-tenant schema and delivery/CRM/AI tables are deployed; 20 public tables have RLS enabled.
- Seven migrations are recorded in Supabase, including the platform Pilot registry.
- Django foundation, Supabase JWKS JWT authentication, authenticated identity, organization listing and eight read-only tenant collection endpoints are integrated.
- Guarded organization bootstrap and organization membership management Django commands are integrated. They are dry-run by default and require explicit confirmation to mutate data.
- Platform Pilot API and separate `platform_pilots` registry are integrated.
- Pilot registry migration `20261130201700_zirconai_platform_pilot_registry` is applied to Supabase.
- Registry security was checked: RLS enabled; `anon` and `authenticated` have no SELECT privilege.
- Initial Pilot account `yassine.elhif@zirconai.fr` is provisioned and its enabled registry row was verified against the confirmed Supabase Auth user.
- Next.js 15 frontend is integrated: landing page, Supabase sign-up/sign-in, protected dashboard, organization overview, read-only module pages and authenticated same-origin Django proxy.
- Read-only Pilot Control Center is integrated at `/dashboard/pilot`.
- Frontend CI passed TypeScript validation and Next.js production build on the rebased PR code. Backend CI passed Python 3.10, 3.11, 3.12 and 3.13 matrix checks on the PR code.

## Still required before production

- Validate a real browser session for the provisioned Pilot and confirm `/api/v1/platform/pilot/overview/` succeeds through the Next.js proxy.
- Provision the first organization and Owner through the guarded bootstrap procedure, after validating the workflow and target data.
- Build and test browser/API workflows for organization lifecycle, membership invitations, role changes and revocations. Membership management currently exists as server-side management commands, not public REST endpoints.
- Build write APIs and CRUD screens for projects, applications, CRM, support, monitoring and maintenance. Current collection APIs remain read-only.
- Add monitoring ingestion, alert evaluation, background workers and event deduplication.
- Add Victor AI provider adapters, tool permissions, cost controls and human approval execution.
- Add automated RLS policy tests and full end-to-end integration tests using controlled test accounts.
- Add a dependency lockfile and run repeatable clean-install builds.
- Configure production secrets, SMTP/redirect allowlists, backups, observability and deployment pipeline.
- Perform security review and production acceptance tests.
- Rotate the Supabase secret key that was inadvertently shared in a chat and update only the server-side secret store; never expose it to frontend code or Git.

## Hosting and deployment

- Hosting/deployment remains intentionally deferred. Vercel has not been configured or deployed.
- The backend also has an OVH Cloud Web runbook and entry point, but actual OVH runtime, DNS/TLS, environment variables and SSH installation are not configured.
- Do not point production domains or change OVH DNS until the selected hosting architecture is approved and tested.

## Security boundaries

- No Supabase secret/service-role key is stored in Git or exposed to the frontend.
- Django validates Supabase JWT signatures against the project's JWKS endpoint and checks issuer/audience.
- Tenant data requests forward the verified user's JWT to PostgREST so RLS remains authoritative.
- Platform Pilot authorization is checked server-side against `platform_pilots`; JWT user-editable metadata is not trusted.
- The Pilot Control Center is read-only. One initial Platform Pilot account is provisioned; real browser/API access still requires end-to-end validation.
- No production organization, Owner, invitation or membership has been created.
