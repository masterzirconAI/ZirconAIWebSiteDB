# ZirconAI Platform Foundation

Socle technique de la plateforme de pilotage ZirconAI : projets de bout en bout, portefeuille SaaS, maintenance, livraisons, hypercare, Victor AI et ZirconAI Foundation Studio.

## Dépôt
- GitHub : https://github.com/masterzirconAI/ZirconAIWebSiteDB
- Branche de travail : feature/zirconai-platform-foundation
- Projet Supabase cible demandé : unygwjayhkutkuciethp

## État actuel
Le socle Django initial, un endpoint de santé, un premier schéma SQL multi-tenant et la documentation d'architecture sont versionnés. Cette livraison est une fondation initiale, pas encore la plateforme fonctionnelle complète.

**Blocage Supabase :** l'intégration connectée ne donne actuellement pas accès au projet unygwjayhkutkuciethp. Le projet visible par l'intégration est un autre projet (odwcbbfbdxnxifgfwrwu). Aucune migration n'a été exécutée sur ce projet différent. Voir docs/database/DATABASE.md.

## Démarrage local
Python 3.12+ recommandé.

\`\`\`bash
python -m venv .venv
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
# Linux/macOS
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
\`\`\`

Renseigner DJANGO_SECRET_KEY dans .env. Pour un démarrage local uniquement, mettre DJANGO_DEBUG=true.

\`\`\`bash
cd backend
python manage.py check
python manage.py migrate
python manage.py runserver
\`\`\`

API health : http://127.0.0.1:8000/api/v1/health/

## Base Supabase
1. Confirmer que le compte Supabase connecté a accès au projet unygwjayhkutkuciethp.
2. Inspecter l'état et les migrations existantes.
3. Sauvegarder avant toute modification.
4. Examiner supabase/migrations/20261130120000_zirconai_core_foundation.sql.
5. Appliquer la migration via la procédure de déploiement approuvée.
6. Exécuter les tests RLS et Supabase Security Advisor.
7. Ne jamais utiliser le projet odwcbbfbdxnxifgfwrwu comme substitut.

## Sécurité
- Aucun secret ne doit être commité.
- SUPABASE_SECRET_KEY est strictement serveur.
- Les écritures métier sont backend-only dans cette phase.
- L'authentification JWT Supabase vers Django reste à implémenter avant toute ouverture à des utilisateurs.

## Documentation
- docs/architecture/OVERVIEW.md
- docs/database/DATABASE.md
- docs/security/SECURITY.md
- docs/DELIVERY-STATUS.md
