# ZirconAI Platform

Plateforme de pilotage technologique end-to-end : discovery, architecture, delivery, CRM, support, maintenance, supervision et opérations IA gouvernées.

## Repository
- GitHub : https://github.com/masterzirconAI/ZirconAIWebSiteDB
- Branche : `feature/zirconai-control-center`
- Pull request : https://github.com/masterzirconAI/ZirconAIWebSiteDB/pull/7
- Supabase : projet `unygwjayhkutkuciethp` (eu-west-1)

## Fonctionnalités livrées dans la branche
- Socle Supabase multi-tenant, RLS, CRM, delivery, support, maintenance, monitoring et gouvernance IA.
- API Django avec vérification JWT Supabase, découverte des organisations et lectures tenant-scoped.
- Création de projets contrôlée par rôle et journalisée.
- Collections de projets, tâches, jalons, livrables, décisions, CRM, support, supervision et opérations IA.
- Ingestion d'événements monitoring par secret serveur, déduplication et évaluation des alertes.
- Création automatique d'incidents pour les règles d'alerte error/critical correspondantes.
- Frontend Next.js avec connexion Supabase, dashboard, vues opérationnelles et formulaire de création de projets.

La plateforme n'est pas encore prête pour la production. Victor AI, les workflows complets, les notifications, l'administration de règles, les tests d'isolation et l'hébergement restent à finaliser.

## Backend local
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

Configurer `DJANGO_SECRET_KEY`, `SUPABASE_URL`, `SUPABASE_JWKS_URL`, `SUPABASE_JWT_ISSUER` et `DATABASE_URL`. Le compte de base de données et le secret d'ingestion monitoring restent côté serveur uniquement.

```bash
cd backend
python manage.py check
python manage.py test
python manage.py runserver
```

## Frontend local
Node.js 22+.

```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Configurer :
- `NEXT_PUBLIC_SUPABASE_URL`
- `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` (clé publique uniquement)
- `API_BASE_URL` (URL serveur Django, jamais préfixée NEXT_PUBLIC)

Ne jamais exposer une clé Supabase secret/service-role ou un mot de passe de base de données dans le navigateur ou dans une variable `NEXT_PUBLIC_*`.

## API
Toutes les routes API sont sous `/api/v1`. Les routes authentifiées nécessitent un bearer token Supabase.

- `GET /health/`
- `GET /me/`
- `GET /organizations/`
- `GET /organizations/{organization_id}/{resource}/`
- `POST /organizations/{organization_id}/projects/`
- `POST /organizations/{organization_id}/tasks/`
- `PATCH /organizations/{organization_id}/tasks/`
- `POST /organizations/{organization_id}/alert-rules/`
- `PATCH /organizations/{organization_id}/incidents/`
- `PATCH /organizations/{organization_id}/ai-approval-requests/`
- `POST /monitoring/ingest/` (secret serveur `X-ZirconAI-Ingestion-Key`)

Collections tenant-scoped : `projects`, `applications`, `incidents`, `service-requests`, `maintenance-plans`, `crm-contacts`, `crm-opportunities`, `monitoring-events`, `tasks`, `milestones`, `deliverables`, `decisions`, `approval-requests`, `ai-agent-runs`, `ai-approval-requests`, `alert-rules`.

Les lectures tenant-scoped vérifient explicitement l'adhésion dans `organization_memberships`. Les données de gouvernance IA sont réservées aux rôles owner, pilot, admin et tech_lead. La création de projet est réservée aux rôles owner, pilot, admin, project_manager et tech_lead.

## First Pilot provisioning
Create and confirm the user in Supabase Auth first, then run `python manage.py provision_pilot` with `ZIRCONAI_BOOTSTRAP_USER_ID`, `ZIRCONAI_BOOTSTRAP_ORG_NAME` and `ZIRCONAI_BOOTSTRAP_ORG_SLUG` set in the backend environment. The command provisions the organization owner and platform Pilot registry; it never creates a password. See `docs/deployment/OVH-VPS-DOCKER.md`.

## Supabase
Les migrations versionnées sont dans `supabase/migrations/`. Vérifier l'historique distant avant d'appliquer une migration. La cible attendue est le projet ci-dessus.

## Sécurité et production
- Activer Leaked Password Protection dans Supabase Auth.
- Configurer le signing JWT asymétrique ES256/RS256.
- Garder `DATABASE_URL`, `MONITORING_INGESTION_TOKEN` et les secrets fournisseurs côté serveur.
- Ajouter des tests d'isolation tenant/RLS et de rotation de clés.
- Provisionner la première organisation ZirconAI et le compte Pilot via un processus administrateur sécurisé.
- Configurer OVH, DNS/TLS, sauvegardes, observabilité et rollback avant mise en production.
- Exiger une approbation humaine avant toute action privilégiée de Victor AI.

## Documentation
- `docs/deployment/OVH-VPS-DOCKER.md`
- `docs/API.md`
- `docs/DELIVERY-STATUS.md`
- Documentation architecture, base de données, sécurité et déploiement sous `docs/`.
