# ZirconAI Pilot Control Center

## Authorization model

A platform Pilot is not an organization member role. Platform operators are registered separately in `public.platform_pilots`; organization roles remain scoped to `organization_memberships`.

The migration `supabase/migrations/20261130201700_zirconai_platform_pilot_registry.sql` creates the registry with RLS enabled, no authenticated/anonymous grants and no client policies.

A user gains platform overview access only when their verified Supabase Auth user ID has an enabled row in `platform_pilots`. The backend checks this table using its server-only `SUPABASE_SECRET_KEY`. It does not trust JWT user_metadata or app_metadata as an authorization source.

## Read-only endpoint

`GET /api/v1/platform/pilot/overview/`

Returns:
- Summary counts for organizations, active/suspended organizations and memberships.
- Up to 200 organizations with member counts.
- Up to 50 recent audit events.

The endpoint is read-only. It does not create organizations, invite users, change roles, suspend tenants or modify audit records. All queries are performed by the backend; the Supabase secret key must never be exposed to a browser.

## Provisioning a Pilot operator

There is intentionally no self-service or public API to grant the platform Pilot role. Provision the role only through a reviewed, trusted operator procedure after verifying the person's identity and Supabase Auth user ID. Do not assign Pilot through `organization_memberships` or editable JWT metadata.

Initial provisioned operator:
- Email: `yassine.elhif@zirconai.fr`
- Auth user ID: `e8eb29c1-4d5d-4cfe-83a0-539c61c37b80`
- Registry state: `enabled = true`
- Verification: the row was read back by joining `platform_pilots` to `auth.users`.

## Current limitations

- The migration is applied to Supabase project `unygwjayhkutkuciethp`.
- The registry has RLS enabled; `anon` and `authenticated` have no SELECT privilege.
- The API currently exposes read-only overview data. Organization lifecycle actions, member administration, role management and audit search are not exposed through this endpoint.
- Lists are capped (200 organizations, 5,000 memberships, 50 audit events); this is not yet a paginated enterprise reporting API.
- The Pilot account is provisioned, but a full end-to-end browser session and live endpoint test remain to be completed.

## Frontend integration

The Next.js dashboard includes a navigation link to the Pilot page only when the protected backend overview endpoint returns success. The page itself requests the same endpoint through the authenticated same-origin proxy. This visibility check is only a navigation convenience; Django is the authorization boundary.

The current page is read-only. It does not expose organization creation, suspension, member invitations, role changes or revocation.

## Verification performed

- Confirmed the Supabase project is active in `eu-west-1`.
- Confirmed migration `20261130201700` is recorded.
- Confirmed RLS is enabled on `public.platform_pilots`.
- Confirmed neither `anon` nor `authenticated` has SELECT privilege on the registry.
- Confirmed the initial Pilot registry row is enabled and matches the confirmed Auth user ID.
