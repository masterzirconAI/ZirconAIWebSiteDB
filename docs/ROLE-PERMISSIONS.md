# ZirconAI — Role and Permission Matrix

Status: proposed authorization contract. This document does not grant database privileges or change live RLS policies.

## Existing database contract

The live `organization_memberships.role` constraint currently accepts exactly:
- `owner`
- `pilot`
- `admin`
- `project_manager`
- `tech_lead`
- `developer`
- `support`
- `client_admin`
- `client_user`
- `observer`

Authorization must be derived from the authenticated user's `organization_memberships` rows. Never authorize from editable `user_metadata`, a browser-supplied role, or an organization ID alone.

## Permission vocabulary

- **Read**: view records in organizations where the user has an active membership.
- **Create**: create records with `organization_id` assigned and validated server-side.
- **Update**: modify only allowed fields on records within the member's organization.
- **Delete**: no hard-delete permission is granted by this matrix. Use an audited archive/cancel workflow where the domain supports it.
- **Manage members**: invite, change and revoke memberships, subject to owner protection and audit logging.
- **Global Pilot**: platform operations only; access to customer data must still be explicitly scoped and audited.

## Proposed matrix

| Role | Projects | Project tasks | Applications | Incidents | Service requests | CRM contacts | Monitoring | Maintenance | Memberships |
|---|---|---|---|---|---|---|---|---|---|
| pilot | Read; platform administration | Read; platform administration | Read; platform administration | Read; platform administration | Read; platform administration | Read only when support case requires it | Read; platform administration | Read; platform administration | Platform support; audited |
| owner | Full CRUD except hard delete | Full CRUD except hard delete | Full CRUD except hard delete | Full CRUD except hard delete | Full CRUD except hard delete | Full CRUD except hard delete | Read; acknowledge/assign | Full CRUD except hard delete | Manage all except transfer/remove last owner |
| admin | Full CRUD except hard delete | Full CRUD except hard delete | Full CRUD except hard delete | Full CRUD except hard delete | Full CRUD except hard delete | Full CRUD except hard delete | Read; acknowledge/assign | Full CRUD except hard delete | Manage non-owner memberships |
| project_manager | Create/read/update | Create/read/update/assign | Read; update project links | Read; create/update project incidents | Read; create/update project requests | Read | Read project-related events | Read; create/update project plans | None |
| tech_lead | Read/update assigned projects | Create/read/update/assign | Read/update technical metadata | Read/create/update/assign | Read/update technical requests | Read only when project-related | Read/acknowledge project-related events | Read/update technical plans | None |
| developer | Read assigned projects | Read; update assigned tasks | Read assigned applications | Read/raise/update assigned incidents | Read/create own technical requests | None by default | Read related events | Read assigned plans | None |
| support | Read support-relevant project/application data | Read | Read | Read/create/update/assign | Read/create/update/assign | Read/update support-related contact fields | Read/acknowledge events | Read | None |
| client_admin | Read client-visible projects/tasks/applications/incidents/requests | Read client-visible tasks | Read client-visible applications | Read; raise incidents | Create/read/update own organization's requests | Read/create/update client contacts | Read client-visible events | Read client-visible plans | Manage client_user memberships only |
| client_user | Read explicitly shared project/application information | Read assigned/shared tasks | Read explicitly shared applications | Read; raise incidents | Create/read own requests | None | Read explicitly shared events | Read explicitly shared plans | None |
| observer | Read-only scoped access to approved records | Read-only | Read-only | Read-only | Read-only | Read-only only if granted | Read-only | Read-only | None |

## Mandatory enforcement rules

1. Every request must validate the JWT signature, issuer, audience, expiry and subject.
2. Resolve the user's membership for the target organization on the server for every write request. A caller-supplied role is never authoritative.
3. For related records (project, application, task, milestone, contact, resource), verify that the referenced parent belongs to the same organization before insert or reassignment.
4. For updates, restrict writable fields per role and verify both old and new organization ownership. Do not allow changing `organization_id`, ownership, creator or audit fields through generic payload binding.
5. Apply both RLS `USING` and `WITH CHECK` predicates for update policies. An update also requires a matching select policy.
6. Keep hard deletes disabled for business records. Prefer status transitions, archival and audit events.
7. Protect the last `owner`; prevent demotion/removal of the last owner and require an audited owner-transfer operation.
8. Keep audit logs append-only for application roles.
9. Client roles are tenant-scoped and must not read internal CRM, operational notes or other customers' records.
10. Pilot access is not a blanket bypass of tenant RLS. Any exceptional support access must be explicitly scoped, time-bounded and audited.

## Current implementation state

- Live membership role values are constrained as listed above.
- The current project has no rows in `organization_memberships`; no production role assignment can be inferred or tested with a real member account yet.
- Current authenticated grants on the eight operational collections are SELECT-only.
- Current RLS policies on these collections are read-only and membership-scoped.
- Django tenant collection endpoints are GET-only and forward the caller's verified Supabase JWT to PostgREST.
- Frontend operational workspaces are read-only.
- This proposed matrix is documentation only. Do not add INSERT/UPDATE/DELETE grants or policies until the matrix is approved, write endpoints and audit behavior are implemented, and integration tests verify tenant isolation.

## Release gate for write access

- [ ] Product owner approves this role matrix.
- [ ] Add membership status/active-state handling if required by the product model.
- [ ] Implement server-side permission checks and field-level allowlists.
- [ ] Implement organization-safe relationship validation.
- [ ] Add RLS policies with matching `USING` and `WITH CHECK` expressions.
- [ ] Add automated tests for allowed and denied role/action combinations.
- [ ] Test cross-tenant read, insert, update, reassignment and delete attempts.
- [ ] Run Supabase Security Advisor and review all findings.
- [ ] Only then expose the matching frontend actions.
