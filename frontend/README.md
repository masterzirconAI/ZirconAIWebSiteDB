# ZirconAI Control Center

A React + TypeScript workspace frontend using Supabase Auth and the Django tenant API.

## Local development

1. Copy `.env.example` to `.env`.
2. Set `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` from the Supabase project settings. These are public browser configuration values; never use a Supabase secret or service-role key here.
3. Set `VITE_API_BASE_URL` to the Django API base URL.
4. Install and run:

```bash
npm install
npm run dev
```

## Current scope

- Supabase email/password sign-in and sign-out.
- Authenticated identity token passed to the backend API.
- Organization discovery and tenant switching.
- Read views for projects, applications, incidents, support, maintenance, CRM and monitoring events.
- Project creation for roles permitted by the backend.

The API remains the authorization boundary. The browser never decides tenant roles and never receives database credentials. Account creation and Pilot provisioning remain administrator-controlled.
