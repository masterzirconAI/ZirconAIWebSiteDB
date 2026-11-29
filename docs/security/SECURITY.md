# Security Baseline

- Never commit secrets or credentials.
- Never expose Supabase secret/service-role keys in frontend bundles.
- Keep public signup disabled until onboarding and authorization are reviewed.
- RLS is enabled on every table in the initial migration.
- Anonymous access is revoked; authenticated access is read-only.
- Backend must validate Supabase Auth JWTs and resolve organization membership on every tenant-scoped request before production.
- Do not trust user-editable JWT user_metadata for authorization.
- Apply least privilege to DB roles, Storage buckets and integration credentials.
- Use private Storage buckets, signed URLs, MIME/size checks and malware scanning for uploads.
- Require human approval for production deployments, destructive changes and privileged AI actions.
- Review Supabase Security Advisor and test RLS policies before production.
