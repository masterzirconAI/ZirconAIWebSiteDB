# Security Baseline

- Never commit secrets, database passwords or Supabase service-role/secret keys.
- Never expose Supabase secret keys in browser bundles.
- Supabase RLS is enabled on all 20 public tables.
- Anonymous access is revoked; authenticated SQL grants are read-only.
- Django validates asymmetric Supabase access tokens using the project's JWKS endpoint, issuer and audience.
- Authorization roles must be loaded from `organization_memberships`; never trust user-editable `user_metadata`.
- Before every tenant-scoped API operation, validate active organization membership and role.
- Keep public signup disabled until onboarding, role assignment and account recovery are reviewed.
- Use private Storage buckets, signed URLs, MIME/size checks and malware scanning for uploads.
- Require human approval for production deployments, destructive changes and privileged AI actions.
- Review Supabase Security Advisor and automated RLS tests before production.
