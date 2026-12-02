# Déploiement ZirconAI sur OVH VPS avec Docker

## Objectif et périmètre

Ce guide prépare le déploiement du Control Center sur un VPS OVH, sans remplacer le site vitrine existant `zirconai.fr`.

- Sous-domaine proposé : `platform.zirconai.fr`
- Frontend : Next.js, exposé uniquement sur `127.0.0.1:3000`
- Backend : Django/Gunicorn, accessible uniquement sur le réseau Docker
- Authentification et base : projet Supabase `unygwjayhkutkuciethp`
- Reverse proxy et TLS : Nginx sur l'hôte + Certbot

Aucun déploiement n'a été exécuté depuis ce dépôt. La PR #7 doit être revue et fusionnée avant de déployer en production. Ne déploie pas une branche de développement comme version de production.

## 1. DNS et VPS

1. Créer un enregistrement DNS de type A pour `platform.zirconai.fr` vers l'adresse IPv4 publique du VPS.
2. Conserver les enregistrements existants de `zirconai.fr` et du site vitrine.
3. Vérifier que le VPS est joignable en SSH.
4. Autoriser les ports TCP 22, 80 et 443 dans le firewall OVH et le firewall système. Ne pas ouvrir les ports 3000 ou 8000 sur Internet.

## 2. Installer les composants hôte

Installer et vérifier :
- Docker Engine
- Docker Compose v2 (`docker compose`)
- Nginx
- Certbot et son plugin Nginx

Les versions et commandes d'installation dépendent de la distribution Linux installée sur le VPS. Utiliser les dépôts officiels adaptés à cette distribution.

## 3. Récupérer le code validé

Après revue et fusion de la PR #7 :
```bash
git clone https://github.com/masterzirconAI/ZirconAIWebSiteDB.git
cd ZirconAIWebSiteDB
git checkout main
```

Si le dépôt est déjà présent, faire un `git pull` sur `main` après validation du commit attendu.

## 4. Configurer les secrets

```bash
cp deploy.env.example .env
chmod 600 .env
nano .env
```

Renseigner les valeurs réelles :
- `DJANGO_SECRET_KEY` : secret aléatoire long et unique.
- `DATABASE_URL` : chaîne Postgres fournie par Supabase. Privilégier le transaction pooler/Supavisor pour l'application et conserver `sslmode=require`.
- `SUPABASE_PUBLISHABLE_KEY` et `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` : clé publishable du projet, jamais la clé secret/service-role.
- `MONITORING_INGESTION_TOKEN` : secret aléatoire distinct, à partager uniquement avec les connecteurs autorisés.
- `NEXT_PUBLIC_SUPABASE_URL` : URL du projet Supabase.

Ne mets jamais le mot de passe Postgres, le secret Django, le secret d'ingestion ou une clé Supabase secret/service-role dans Git, dans le frontend ou dans une variable `NEXT_PUBLIC_*`. Le fichier `.env` est ignoré par Git et doit rester sur le VPS.

## 5. Construire et démarrer

Depuis la racine du dépôt :
```bash
docker compose config
docker compose build --pull
docker compose up -d
docker compose ps
```

Le backend n'expose aucun port hôte. Le frontend écoute sur `127.0.0.1:3000`. Le proxy Next.js communique avec Django via `http://backend:8000` sur le réseau Docker.

Vérifier les logs :
```bash
docker compose logs --tail=200 backend
docker compose logs --tail=200 frontend
```

Vérifier le healthcheck Django depuis le conteneur :
```bash
docker compose exec backend python -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/').read().decode())"
```

## 6. Configurer Nginx

Copier la configuration :
```bash
sudo cp infra/nginx/platform.zirconai.fr.conf /etc/nginx/sites-available/platform.zirconai.fr
sudo ln -s /etc/nginx/sites-available/platform.zirconai.fr /etc/nginx/sites-enabled/platform.zirconai.fr
sudo nginx -t
sudo systemctl reload nginx
```

Émettre le certificat TLS :
```bash
sudo certbot --nginx -d platform.zirconai.fr
```

Certbot doit pouvoir joindre le VPS sur le port 80. Vérifier le renouvellement automatique avec la commande Certbot prévue par la distribution.

## 7. Configurer Supabase Auth

Dans le dashboard Supabase, mettre à jour les URL d'authentification :
- Site URL : `https://platform.zirconai.fr`
- Redirect URLs : `https://platform.zirconai.fr/**`

Activer également Leaked Password Protection dans les paramètres Auth. Vérifier que le signing JWT est asymétrique (ES256/RS256) et que l'issuer/JWKS configurés dans le backend correspondent au projet.

## 8. Vérifications avant ouverture

- `https://platform.zirconai.fr/api/v1/health/` retourne un statut OK et une base accessible.
- La page de connexion Next.js est accessible en HTTPS.
- La connexion Supabase fonctionne avec un compte de test.
- Un membre ne voit que les organisations dont il est membre.
- Un utilisateur non privilégié ne peut pas lire les approbations IA ou gérer les règles d'alerte.
- La création de projet, la création de règle et les transitions d'incident sont contrôlées par le backend.
- Le connecteur monitoring ne fonctionne qu'après configuration du secret côté serveur.
- Les logs ne contiennent ni secrets ni jetons d'accès.

Ne crée pas de compte Pilot avec un mot de passe par défaut. Crée d'abord le compte dans Supabase Auth, puis ajoute son adhésion à l'organisation via une procédure administrative contrôlée.

## 9. Provisionner le premier compte Pilot

1. Créer le compte dans Supabase Auth (email/password ou fournisseur activé par l'administrateur).
2. Confirmer l'adresse e-mail.
3. Récupérer l'UUID de cet utilisateur depuis le dashboard Supabase Auth.
4. Exécuter la commande de provisionnement depuis le VPS avec l'UUID et le nom/slug de l'organisation :

```bash
docker compose exec \
  -e ZIRCONAI_BOOTSTRAP_USER_ID="UUID_AUTH_CONFIRME" \
  -e ZIRCONAI_BOOTSTRAP_ORG_NAME="ZirconAI" \
  -e ZIRCONAI_BOOTSTRAP_ORG_SLUG="zirconai" \
  backend python manage.py provision_pilot
```

La commande vérifie que l'utilisateur existe dans `auth.users` et que son e-mail est confirmé. Elle crée l'organisation si nécessaire, attribue le rôle `owner`, active le registre `platform_pilots` et écrit un événement d'audit. Elle ne crée aucun compte Auth et ne définit aucun mot de passe. Ne fournis jamais un mot de passe par défaut.

## 10. Mise à jour et retour arrière

Pour mettre à jour :
```bash
git fetch origin
git checkout main
git pull --ff-only origin main
docker compose build --pull
docker compose up -d
docker compose ps
```

Avant chaque mise à jour, sauvegarder les données Supabase selon la politique de sauvegarde retenue et noter le commit actuellement déployé. En cas d'échec, revenir au commit Git précédent, reconstruire les images et redémarrer les services. Ne pas supprimer les volumes ou les données persistantes lors d'un rollback.

## 11. Limites actuelles

- Ce dépôt fournit les fichiers Docker, Compose et Nginx, mais aucun VPS n'a été provisionné ou configuré depuis cette session.
- Le secret d'ingestion monitoring doit être injecté dans l'environnement backend et communiqué séparément aux connecteurs.
- Les workers de notifications, d'escalade et d'exécution Victor AI ne sont pas encore déployés.
- Les workflows métier complets et les tests de bout en bout doivent être achevés avant une mise en production générale.
