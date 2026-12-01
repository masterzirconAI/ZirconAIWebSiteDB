# ZirconAI Control Center — Next.js

Next.js 15 application using Supabase Auth and the Django tenant API.

## Local development

1. Copy `.env.example` to `.env.local`.
2. Configure `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` from Supabase project settings. The publishable key is public; never place a Supabase secret/service-role key in a `NEXT_PUBLIC_*` variable.
3. Configure `API_BASE_URL` with the server-side Django API base URL.
4. Install and run:

```bash
npm install
npm run dev
```

## Current scope

- Supabase email/password sign-in and sign-up.
- Authenticated dashboard and organization discovery.
- Tenant-scoped views for projects, applications, incidents, service requests, tasks, milestones, deliverables, decisions, CRM, monitoring, maintenance and governed AI operations.
- Role-gated project creation.
- Role-gated alert-rule creation for owner, pilot, admin and tech_lead roles.
- Next.js API proxy with an allow-list; caller access tokens are forwarded to Django.

The Django API remains the authorization boundary. The browser never decides tenant permissions and never receives database or monitoring-ingestion credentials. Account creation, organization membership and Pilot provisioning remain administrator-controlled.
