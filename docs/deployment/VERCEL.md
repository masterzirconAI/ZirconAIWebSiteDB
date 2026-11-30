# Déploiement ZirconAI sur Vercel

## Architecture
- API Django : Vercel Python Runtime (détection native Django via `manage.py`).
- PostgreSQL et authentification : Supabase, projet `unygwjayhkutkuciethp` (eu-west-1).
- Source : GitHub `masterzirconAI/ZirconAIWebSiteDB`, branche `feature/zirconai-platform-foundation`.
- Domaine API prévu : `api.zirconai.fr`.
- Site vitrine principal : reste hébergé séparément sur OVH.

## Préparation du dépôt
- `manage.py` à la racine pour la détection Django par Vercel ; il ajoute `backend/` à `sys.path`.
- `.python-version` épingle Python 3.12.
- Dépendances déclarées dans `pyproject.toml`.
- `STATIC_ROOT` est `public/static`. Vercel lance automatiquement `collectstatic` pendant le build lorsque `STATIC_ROOT` est configuré.
- Django expose WSGI et ASGI ; Vercel choisit ASGI lorsque les deux sont configurés.

## Importer le projet
1. Dans Vercel, Add New > Project.
2. Importer `masterzirconAI/ZirconAIWebSiteDB`.
3. Choisir la branche `feature/zirconai-platform-foundation` pour le premier déploiement de validation.
4. Laisser Root Directory à la racine du dépôt (`./`), sans sélectionner `backend`.
5. Framework Preset : laisser la détection automatique ou choisir Django si proposé.
6. Ne pas ajouter de commande de démarrage Gunicorn : le runtime Python Vercel charge l'application Django directement.
7. Lancer un Preview Deployment. Ne pas promouvoir en production avant validation.

## Variables d'environnement Vercel
Les ajouter dans Project Settings > Environment Variables. Commencer par Preview et Production ; ne jamais les commiter.

- `DJANGO_DEBUG=false`
- `DJANGO_SECRET_KEY` : valeur aléatoire forte, générée localement.
- `DJANGO_ALLOWED_HOSTS=api.zirconai.fr,.vercel.app,localhost,127.0.0.1`
- `DJANGO_CSRF_TRUSTED_ORIGINS=https://api.zirconai.fr,https://*.vercel.app`
- `SUPABASE_URL=https://unygwjayhkutkuciethp.supabase.co`
- `SUPABASE_PUBLISHABLE_KEY` : clé publishable du projet.
- `SUPABASE_JWKS_URL=https://unygwjayhkutkuciethp.supabase.co/auth/v1/.well-known/jwks.json`
- `SUPABASE_JWT_ISSUER=https://unygwjayhkutkuciethp.supabase.co/auth/v1`
- `DATABASE_URL` : chaîne PostgreSQL du pooler Supabase en mode transaction (port et paramètres fournis par Supabase Connect). Ne pas utiliser le mot de passe dans le dépôt ou le chat.

La clé Supabase secret/service-role ne doit jamais être exposée au navigateur ni ajoutée à ces variables si l'API n'en a pas explicitement besoin. Le backend actuel valide les JWT Supabase et s'appuie sur les politiques RLS.

## Domaine personnalisé
1. Déployer d'abord une Preview et vérifier l'URL `.vercel.app`.
2. Dans Vercel > Project > Settings > Domains, ajouter `api.zirconai.fr`.
3. Relever l'enregistrement DNS exact affiché par Vercel.
4. Dans OVH > Domaines > zirconai.fr > Zone DNS, créer uniquement l'enregistrement demandé pour le sous-domaine `api`. Ne pas modifier les entrées de `zirconai.fr`, `www`, MX ou autres services.
5. Attendre la validation DNS et le certificat TLS Vercel.

## Vérifications après déploiement
- `https://<deployment-url>/api/v1/health/` doit retourner un JSON `status: ok` et `database: ok`.
- `GET /api/v1/me/` doit refuser un appel sans JWT et répondre avec un JWT Supabase valide.
- Vérifier les logs Vercel et la connexion PostgreSQL.
- Les routes métier actuelles sont en lecture seule. Le CRUD complet, le frontend, les workers persistants, l'orchestration Victor et les fonctions de monitoring ne sont pas encore livrés.

## Limites d'architecture à garder en tête
Vercel Functions sont adaptées aux requêtes HTTP, pas à un worker permanent ou à une boucle de traitement continue. Les traitements longs/récurrents (monitoring, synchronisation, agents et tâches planifiées) devront être déclenchés par une file/cron ou hébergés dans un service worker séparé. Les fichiers téléversés doivent être stockés dans un stockage externe durable, pas sur le disque local de la fonction.
