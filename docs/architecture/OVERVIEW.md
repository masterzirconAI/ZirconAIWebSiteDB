# ZirconAI Platform — Architecture Overview

## Product domains
- Pilot Control Center: internal administration and operations.
- Client Portal: tenant-scoped project, application, delivery and support access.
- Project Lifecycle: discovery through delivery, hypercare and maintenance.
- SaaS & Application Portfolio: ownership, environments, releases and dependencies.
- ZirconAI Foundation Studio: infrastructure/application monitoring, events, alerts, anomalies and incidents.
- Victor AI: governed orchestration of specialist agents with human approval gates.

## Initial implementation
- Django REST backend.
- Supabase PostgreSQL as shared persistence.
- Supabase Auth is the intended identity provider; Django JWT validation is not yet implemented.
- Browser access is restricted by RLS. Sensitive writes and integrations remain server-side.
- Monitoring ingestion will use authenticated machine credentials, resource scoping, validation, idempotency and rate limits.

## Security boundary
The initial migration enables RLS and provides read policies for authenticated tenant members. Writes are backend-only in this phase. Never expose service-role or database secrets to frontend code.
