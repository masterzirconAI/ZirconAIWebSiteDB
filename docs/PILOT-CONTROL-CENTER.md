# ZirconAI Pilot Control Center

## Authorization model

A platform Pilot is not an organization member role. Platform operators are registered separately in `public.platform_pilots`; organization roles remain scoped to `organization_memberships`.

The migration `supabase/migrations/20261130180000_platform_pilot_registry.sql` creates the registry with RLS enabled, no authenticated/anonymous grants and no client policies. Apply it only after confirming the target Supabase project and reviewing the migration.

A user gains platform overview access only when their verified Supabase Auth user ID has an enabled row in `platform_pilots`. The backend checks this table using its server-only `SUPABASE_SECRET_KEY`. It does not trust JWT user_metadata or app_metadata as an authorization source.

## Read-only endpoint

`GET /api/v1/platform/pilot/overview/`

Returns:
- Summary counts for organizations, active/suspended organizations and memberships.
- Up to 200 organizations with member counts.
- Up to 50 recent audit events.

The endpoint is read-only. It does not create organizations, invite users, change roles, suspend tenants or modify audit records. All queries are performed by the backend; the Supabase secret key must never be exposed to a browser.

## Provisioning a Pilot operator

There is intentionally no self-service or public API to grant the platform Pilot role. Provision the initial platform Pilot only through a reviewed, trusted operator procedure after verifying the person's identity and Supabase Auth user ID. Record the authorization in an audited change-management process. Do not assign Pilot through `organization_memberships` or editable JWT metadata.

## Current limitations

- The migration is committed but has not been applied to the live Supabase project.
- Until the registry table exists and an authorized Pilot row is provisioned, the endpoint is expected to deny access or report platform configuration unavailable.
- The API currently exposes read-only overview data. Organization lifecycle actions, member administration, role management and audit search are not exposed through this endpoint.
- Lists are capped (200 organizations, 5,000 memberships, 50 audit events); this is not yet a paginated enterprise reporting API.
- A dedicated frontend control center and end-to-end Pilot test account are still required.

## Frontend workspace

A protected Next.js page is available at `/dashboard/pilot`. It:
- Checks the current Supabase session and forwards the user's access token to the Django API through the allowlisted backend proxy.
- Renders the platform overview only after the backend confirms platform Pilot authorization.
- Shows organization counts, active/suspended totals, membership counts, organization list and recent audit events.
- Provides no create, edit, suspend, invite, role-change or delete actions.

The regular dashboard probes the same protected endpoint and only displays the Pilot navigation link when the API returns success. This is a convenience for navigation, not a security boundary; Django remains the authorization authority.

## CI and release

Frontend CI runs TypeScript validation and a Next.js production build. Merge the backend Pilot API and platform registry migration before expecting this frontend page to return data. The migration remains unapplied to production.
