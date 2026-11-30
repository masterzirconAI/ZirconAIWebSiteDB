# Organization membership operations

All membership administration is performed by Django management commands using a server-side Supabase secret key. The key must never be placed in frontend environment variables or committed to the repository.

## Bootstrap the first organization owner

Create an existing Supabase Auth user first and require that the user's email is confirmed. Configure these variables on the trusted backend host:

- `SUPABASE_URL`
- `SUPABASE_SECRET_KEY` (server-side secret key only)

Dry run (default):

```bash
python manage.py bootstrap_organization_owner \
  --email owner@example.com \
  --organization-name ZirconAI \
  --organization-slug zirconai
```

Apply only after checking the output:

```bash
python manage.py bootstrap_organization_owner \
  --email owner@example.com \
  --organization-name ZirconAI \
  --organization-slug zirconai \
  --apply --confirm CREATE_ORG_AND_OWNER
```

The command refuses unknown/unconfirmed users and duplicate organization slugs. It creates the organization, assigns the first `owner` membership and writes an audit event. It attempts compensating cleanup if membership or audit insertion fails.

## List members

Only an existing organization owner can list or manage members. Use the organization UUID from a trusted source.

```bash
python manage.py manage_organization_member \
  --organization-id <organization-uuid> \
  --actor-email owner@example.com \
  --action list
```

## Invite or add a member

```bash
python manage.py manage_organization_member \
  --organization-id <organization-uuid> \
  --actor-email owner@example.com \
  --action invite \
  --member-email teammate@example.com \
  --role developer
```

The command is dry-run unless explicitly confirmed:

```bash
python manage.py manage_organization_member \
  --organization-id <organization-uuid> \
  --actor-email owner@example.com \
  --action invite \
  --member-email teammate@example.com \
  --role developer \
  --apply --confirm MANAGE_ORGANIZATION_MEMBERS
```

Supported organization roles: `owner`, `project_manager`, `tech_lead`, `developer`, `support`, `client_admin`, `client_user`, `observer`. The platform-level `pilot` role cannot be assigned through this organization membership command.

## Change a role

Use `--action change-role --member-email <email> --role <role>`, first without `--apply` to review the dry run, then repeat with `--apply --confirm MANAGE_ORGANIZATION_MEMBERS`.

## Revoke access

Use `--action revoke --member-email <email>`, first as a dry run, then with the same explicit confirmation flags. Revoking organization membership does not delete the user's Supabase Auth account.

## Safety and current limitations

- No production organization, user, invitation or membership is created by these code changes.
- The commands are server-side operational tools, not yet exposed as browser/API endpoints.
- Only an existing organization owner can execute member operations.
- The last organization owner cannot be demoted or revoked.
- Every successful membership mutation is followed by an audit-log write.
- If the audit write fails after a membership change, the change may already have occurred; inspect the database and audit log before retrying.
- The invite flow uses Supabase Auth invitation delivery. Confirm SMTP/email templates and redirect allowlists in the Supabase project before using it.
- Run the Django tests and review the exact Supabase project and target email before applying any production mutation.
