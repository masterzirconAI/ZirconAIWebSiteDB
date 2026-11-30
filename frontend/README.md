# ZirconAI Frontend

Next.js 15 App Router frontend for the ZirconAI platform. Supabase Auth manages browser/server sessions; the dashboard calls the existing Django API, which forwards the user's JWT to Supabase/PostgREST so database RLS remains authoritative.

## Local setup

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

Set:
- `NEXT_PUBLIC_SUPABASE_URL=https://unygwjayhkutkuciethp.supabase.co`
- `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` = the project's publishable key (never use a secret/service-role key)
- `NEXT_PUBLIC_API_BASE_URL` = Django API URL, e.g. `http://127.0.0.1:8000`

Open http://localhost:3000.

## Routes

- `/` public landing page
- `/login` Supabase email/password login
- `/signup` Supabase account registration
- `/dashboard` authenticated dashboard; fetches organizations and read-only tenant collections through Django

## Vercel

Create a separate Vercel project for this frontend:
- Root Directory: `frontend`
- Framework: Next.js
- Production branch: merge the reviewed frontend branch into the chosen production branch first
- Add the three environment variables above to Preview and Production environments
- Deploy Preview first and verify sign-up, login, dashboard and sign-out

The Django API must allow the frontend's origin in CORS/CSRF settings before browser requests are made from the deployed frontend. Do not expose `SUPABASE_SECRET_KEY`, `service_role`, database passwords, or Django secrets in `NEXT_PUBLIC_*` variables.

## Current scope

This initial frontend is an authenticated foundation with a landing page, account creation/login, organization overview and read-only module counters. It does not yet implement CRUD screens, invitation workflows, billing, AI provider integrations, or admin management.
