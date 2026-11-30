# ZirconAI Pilot Control Center

## Authorization model

A platform Pilot is not an organization member role. Platform operators are registered separately in `public.platform_pilots`; organization roles remain scoped to `organization_memberships`.

The migration `supabase/migrations/20261130201700_zirconai_platform_pilot_registry.sql` creates the registry with RLS enabled, no authenticated/anonymous grants and no client policies. Apply it only after confirming the target Supabase project and reviewing the migration.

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

- The migration `20261130201700_zirconai_platform_pilot_registry` has been applied to Supabase project `unygwjayhkutkuciethp`.
- The registry table exists, RLS is enabled, and `anon`/`authenticated` have no SELECT privilege. The registry currently contains zero Pilot accounts, so no user can access the page until a trusted operator provisions an approved Auth user ID.
- The API currently exposes read-only overview data. Organization lifecycle actions, member administration, role management and audit search are not exposed through this endpoint.
- Lists are capped (200 organizations, 5,000 memberships, 50 audit events); this is not yet a paginated enterprise reporting API.
- The read-only frontend is available at `/dashboard/pilot`; no Pilot test account has been provisioned and no end-to-end live Pilot session has been run.

## Frontend integration

The Next.js dashboard includes a navigation link to the Pilot page only when the protected backend overview endpoint returns success. The page itself requests the same endpoint through the authenticated same-origin proxy. This visibility check is only a navigation convenience; Django is the authorization boundary.

The current page is read-only. It does not expose organization creation, suspension, member invitations, role changes or revocation.

## Verification performed

- Confirmed the Supabase project is active in `eu-west-1`.
- Confirmed migration `20261130201700` is recorded.
- Confirmed RLS is enabled on `public.platform_pilots`.
- Confirmed neither `anon` nor `authenticated` has SELECT privilege on the registry.
- Confirmed the registry contains zero rows; no Pilot account has been granted.
