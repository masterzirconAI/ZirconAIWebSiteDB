# ZirconAI Frontend

Next.js 15 App Router frontend for ZirconAI. Supabase Auth manages browser/server sessions. The dashboard calls Django through a same-origin Next.js route handler; Django forwards the user's verified JWT to Supabase/PostgREST, where RLS remains authoritative.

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
- `API_BASE_URL` = Django API URL, e.g. `http://127.0.0.1:8000` (server-side only)

Open http://localhost:3000.

## Routes

- `/` public landing page
- `/login` Supabase email/password login
- `/signup` Supabase account registration
- `/dashboard` authenticated dashboard; fetches organizations and read-only tenant collections through a same-origin Next.js proxy to Django
- `/dashboard/pilot` read-only platform control center; requires an enabled platform Pilot registry entry verified by Django

## Vercel

Create a separate Vercel project for this frontend:
- Root Directory: `frontend`
- Framework: Next.js
- Production branch: merge the reviewed frontend branch into the chosen production branch first
- Add `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, and `API_BASE_URL` to Preview and Production environments
- Deploy Preview first and verify sign-up, login, dashboard and sign-out

The Next.js proxy avoids browser CORS calls to Django. Do not expose `SUPABASE_SECRET_KEY`, `service_role`, database passwords, or Django secrets in `NEXT_PUBLIC_*` variables.

## Current scope

This initial frontend is an authenticated foundation with a landing page, account creation/login, organization overview and read-only module counters. It does not yet implement CRUD screens, invitation workflows, billing, AI provider integrations, or admin management.
