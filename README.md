# ZirconAI Platform

Plateforme ZirconAI de pilotage technologique end-to-end : discovery, architecture, delivery, CRM, support, maintenance, supervision et opérations IA gouvernées.

## Repository
- GitHub: https://github.com/masterzirconAI/ZirconAIWebSiteDB
- Development branch: `feature/zirconai-platform-foundation`
- Current delivery PR: https://github.com/masterzirconAI/ZirconAIWebSiteDB/pull/6
- Supabase project: `unygwjayhkutkuciethp` (eu-west-1)

## Delivered foundation
- Supabase tenant schema and project lifecycle, CRM, service, maintenance, monitoring and governed-AI tables.
- Row Level Security enabled; anonymous database access revoked; authenticated direct SQL grants read-only.
- Django API with Supabase asymmetric JWT verification, health and identity endpoints, organization discovery, tenant-scoped collection reads and role-gated project creation.
- React + TypeScript Control Center with Supabase email/password sign-in, organization switcher, project view/create and operational collection views.
- GitHub Actions checks for backend and frontend builds.

The platform is not yet production-ready. Victor model adapters, event ingestion/alert workers, full lifecycle CRUD, advanced approval execution, complete portal workflows and hosting configuration remain in progress.

## Backend local setup
Python 3.10+.

```bash
python -m venv .venv
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
# Linux/macOS
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Set `DJANGO_SECRET_KEY`, `SUPABASE_URL`, `SUPABASE_JWKS_URL`, `SUPABASE_JWT_ISSUER` and a server-side `DATABASE_URL`. Keep database credentials only in backend environment secrets. Never commit a service-role key or database password.

```bash
cd backend
python manage.py check
python manage.py test
python manage.py runserver
```

API endpoints:
- `GET /api/v1/health/`
- `GET /api/v1/me/`
- `GET /api/v1/organizations/`
- `GET /api/v1/organizations/{organization_id}/{resource}/`
- `POST /api/v1/organizations/{organization_id}/projects/`

Supported collection resources: `projects`, `applications`, `incidents`, `service-requests`, `maintenance-plans`, `crm-contacts`, `crm-opportunities`, `monitoring-events`.

All authenticated routes require a valid Supabase access token. Tenant routes perform an explicit `organization_memberships` lookup using the verified token subject. Because the backend's database connection may bypass RLS, this membership check is a mandatory security control for every new tenant-scoped query and mutation.

## Frontend local setup
Node.js 22+.

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Configure `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY` and `VITE_API_BASE_URL`. Only the Supabase publishable key belongs in browser configuration; never put a secret/service-role key in `VITE_*` variables.

## Supabase
Versioned SQL migrations are under `supabase/migrations/`. Check remote migration history before applying any migration. The intended target is the project ref above; do not substitute another Supabase project.

## Security and production checklist
- Enable leaked-password protection in Supabase Auth.
- Configure asymmetric JWT signing (ES256/RS256) and validate the production issuer/JWKS.
- Store database credentials in backend hosting secrets only.
- Complete RLS and tenant-isolation integration tests.
- Provision the first ZirconAI organization and Pilot account through a secure administrator flow; no default password is seeded.
- Configure hosting, DNS/TLS, backups, logs, metrics and deployment rollback before production.
- Require explicit human approval for privileged Victor AI actions.

## Documentation
See `docs/API.md`, `docs/DELIVERY-STATUS.md` and the architecture, database, security and deployment documents under `docs/`.
