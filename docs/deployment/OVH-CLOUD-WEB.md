# Déploiement ZirconAI sur OVH Cloud Web

## Architecture cible
- Hébergement de l'API Django : OVH Cloud Web, moteur Python.
- Base et authentification : Supabase `unygwjayhkutkuciethp`, via PostgREST et JWT.
- Source : GitHub `masterzirconAI/ZirconAIWebSiteDB`, branche `feature/zirconai-platform-foundation`.
- Entrypoint WSGI OVH : `server.py` à la racine du dépôt.
- Répertoire public OVH : `public/`; les assets Django sont collectés dans `public/static/`.

## Pré-requis à vérifier dans le Manager OVH
1. Ouvrir Web Cloud > Hébergements > sélectionner l'offre Cloud Web.
2. Vérifier qu'un moteur d'exécution Python est disponible et relever sa version exacte.
3. Le projet demande Python >= 3.10. La documentation OVH consultée décrit un moteur nommé `python-3`, mais ne garantit pas la version mineure disponible sur chaque offre. Vérifier impérativement `python3 --version` en SSH et la version de l'interpréteur réellement associée au moteur. Ne pas installer le projet si elle est inférieure à 3.12 : faire confirmer par OVH la version supportée ou héberger l'API sur un runtime compatible.
4. Dans Multisite, associer le sous-domaine API au moteur Python et définir le dossier racine sur le répertoire contenant `server.py` (racine du dépôt).
5. Dans le moteur Python, utiliser le script de lancement `server.py`, le dossier public `public` et l'environnement `production`.

OVH documente officiellement l'exécution d'applications Django sur Cloud Web : moteur Python, script `server.py`, dossier public `public`, multisite associé, virtualenv et redémarrage du daemon. Le tutoriel officiel présente des commandes anciennes ; elles ne doivent pas être copiées sans vérifier les versions actuelles. Références : [guide Cloud Web OVH](https://docs.ovhcloud.com/fr/guides/web-cloud/web-hosting/getting-started-cloud-web) et [guide Django Cloud Web](https://docs.ovhcloud.com/fr/guides/web-cloud/web-hosting/install-django-cms-on-cloud-web).

## Variables d'environnement à créer dans le Manager OVH
Créer les variables dans l'onglet Variables d'environnement. Ne pas déposer de secrets dans GitHub ni dans le répertoire public.

- `DJANGO_DEBUG=false`
- `DJANGO_SECRET_KEY` : générer une valeur aléatoire forte localement, ne pas la réutiliser ailleurs.
- `DJANGO_ALLOWED_HOSTS` : le nom DNS exact de l'API, sans schéma.
- `DJANGO_CSRF_TRUSTED_ORIGINS` : origines HTTPS autorisées, séparées par des virgules.
- `SUPABASE_URL=https://unygwjayhkutkuciethp.supabase.co`
- `SUPABASE_PUBLISHABLE_KEY` : clé publishable du projet, jamais la clé secret/service-role.
- `SUPABASE_JWKS_URL=https://unygwjayhkutkuciethp.supabase.co/auth/v1/.well-known/jwks.json`
- `SUPABASE_JWT_ISSUER=https://unygwjayhkutkuciethp.supabase.co/auth/v1`

## Installation via SSH
Se connecter avec l'hôte, le port et l'utilisateur affichés dans FTP - SSH. Aucun accès root n'est nécessaire.

À la racine du dépôt (après transfert du code par Git/SFTP/outil de déploiement) :

```bash
python3 --version
python3 -m venv venv
. venv/bin/activate
python -m pip install --upgrade pip
python -m pip install .
python backend/manage.py check
python backend/manage.py check --deploy
python backend/manage.py collectstatic --noinput
# Le dossier public/static doit contenir les fichiers collectés
```

Si le binaire `python3` ne correspond pas au moteur Python sélectionné dans OVH, utiliser le chemin Python fourni par le moteur. Vérifier que la version est >= 3.12 avant d'installer les dépendances.

## Redémarrage et vérification
1. Dans OVH Manager > Multisite, redémarrer le daemon Python du sous-domaine API.
2. Tester `https://<sous-domaine-api>/api/v1/health/` ; la réponse attendue est un JSON avec `status: ok` et `database: ok`.
3. Tester `GET /api/v1/me/` avec un JWT Supabase valide.
4. Vérifier les logs et les fichiers statiques.
5. Ne basculer aucun domaine public existant avant validation du sous-domaine de test.

## Limites et sécurité
- Ne jamais communiquer un mot de passe SSH, une clé privée ou un secret Supabase dans la conversation.
- Le secret Django doit être défini dans les variables d'environnement OVH.
- La clé Supabase publishable est publique ; la clé secret/service-role ne doit jamais être exposée au navigateur.
- Les endpoints métier actuels sont en lecture seule. Les fonctions d'écriture, le portail web et les agents Victor ne sont pas encore déployés.
- Les processus de tâches de fond, ordonnanceurs et workers persistants doivent être évalués séparément : l'offre Cloud Web documentée ici sert d'abord le processus web Python.
