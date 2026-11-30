# ZirconAI Platform Foundation

Socle de la plateforme ZirconAI : delivery de bout en bout, portefeuille applicatif, CRM, support, maintenance, Victor AI et ZirconAI Foundation Studio.

## Dépôt et environnements
- GitHub : https://github.com/masterzirconAI/ZirconAIWebSiteDB
- Branche : `feature/zirconai-platform-foundation`
- Pull request : https://github.com/masterzirconAI/ZirconAIWebSiteDB/pull/1
- Supabase : projet `unygwjayhkutkuciethp` (eu-west-1)

## État de livraison
Le schéma Supabase de base est déployé : 20 tables, RLS activé, accès anonyme révoqué et droits SQL authentifiés en lecture seule. Les domaines incluent organisations, adhésions, projets, applications, supervision, incidents, CRM, support, maintenance et opérations IA gouvernées.

Le backend Django comprend la configuration, l'endpoint de santé, la validation des JWT Supabase par JWKS et `GET /api/v1/me/`. La branche contient les tests et le pipeline CI. La plateforme complète et son déploiement de production restent en cours.

## Démarrage local
Python 3.10+.

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# Linux/macOS
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Renseigner `DJANGO_SECRET_KEY`, `SUPABASE_PUBLISHABLE_KEY` et les variables Supabase dans `.env`. La clé publishable est destinée au client ; ne jamais y placer une clé secret/service-role. Pour le développement local uniquement, définir `DJANGO_DEBUG=true`.

```bash
cd backend
python manage.py check
python manage.py test
python manage.py runserver
```

- Santé : http://127.0.0.1:8000/api/v1/health/
- Identité authentifiée : http://127.0.0.1:8000/api/v1/me/ (Bearer JWT Supabase requis)
- Organisations de l'utilisateur : http://127.0.0.1:8000/api/v1/organizations/ (Bearer JWT Supabase requis ; filtrage appliqué par RLS via PostgREST)
- Collections en lecture seule : `/api/v1/projects/`, `/api/v1/applications/`, `/api/v1/incidents/`, `/api/v1/service-requests/`, `/api/v1/tasks/`, `/api/v1/crm/contacts/`, `/api/v1/monitoring/events/`, `/api/v1/maintenance/plans/` (paramètre `organization_id` obligatoire)

## Base de données
Les migrations versionnées dans `supabase/migrations/` correspondent au schéma déployé dans le projet Supabase cible. Vérifier les versions distantes avant toute nouvelle application. Ne jamais utiliser un autre projet comme substitut.

## Sécurité
- Aucun secret ni clé service-role ne doit être commité.
- `SUPABASE_SECRET_KEY` reste strictement côté serveur.
- Le backend doit vérifier l'appartenance à l'organisation avant toute lecture/écriture métier.
- Les rôles doivent provenir de `organization_memberships`, jamais de `user_metadata`.
- Les actions privilégiées de Victor AI exigent une approbation humaine.

## Documentation
- `docs/architecture/OVERVIEW.md`
- `docs/database/DATABASE.md`
- `docs/security/SECURITY.md`
- `docs/DELIVERY-STATUS.md`
- `docs/deployment/VERCEL.md`
- `docs/deployment/OVH-CLOUD-WEB.md` (ancienne option, non utilisée pour l'API)
