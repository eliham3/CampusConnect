# CampusConnect — préparation du déploiement

## 1. Environnements

Conserver trois configurations indépendantes :

- **Développement** : ordinateur local, `DEBUG=True`, e-mails affichés dans la console.
- **Test** : instance distincte, base MariaDB distincte et données de test uniquement.
- **Production** : domaine public, HTTPS, secrets propres à l'environnement, base et stockage persistants.

Ne jamais copier la base contenant les données réelles vers un environnement de test sans anonymisation.

## 2. MariaDB

Le projet utilise le backend Django `django.db.backends.mysql` avec `mysqlclient`.
Les paramètres sont fournis par les variables `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` et `DB_PORT`.

En production, créer un utilisateur MariaDB dédié à l'application, avec les droits nécessaires uniquement sur la base CampusConnect. Éviter le compte `root`. Utiliser un mot de passe fort et une connexion chiffrée si l'hébergeur le permet.

## 3. Variables de production

Définir les variables dans le panneau sécurisé de l'hébergeur (ou dans un fichier `.env` non versionné) :

- `SECRET_KEY` : clé aléatoire privée d'au moins 50 caractères ;
- `DEBUG=False` ;
- `ALLOWED_HOSTS` : nom d'hôte exact, sans `https://` ;
- `CSRF_TRUSTED_ORIGINS` : origine complète, par exemple `https://campusconnect.example` ;
- `SITE_URL` : URL publique HTTPS ;
- paramètres `DB_*` MariaDB ;
- paramètres `EMAIL_*` du fournisseur SMTP ;
- chemins persistants `MEDIA_ROOT` et `PRIVATE_MEDIA_ROOT` si nécessaires.

Générer une clé Django dans l'environnement virtuel :

```powershell
py -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Ne pas envoyer cette clé ni le contenu du fichier `.env` dans une conversation ou un dépôt Git.

## 4. E-mails

En développement, laisser `EMAIL_USE_SMTP=False`. Pour l'environnement de test puis la production, configurer le serveur SMTP du fournisseur choisi, puis `EMAIL_USE_SMTP=True`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` et le mode TLS/SSL correspondant. TLS et SSL ne doivent pas être activés simultanément.

Tester les e-mails de validation, de réinitialisation, d'inactivité et les notifications importantes avant ouverture aux étudiants.

## 5. Fichiers et confidentialité

`MEDIA_ROOT` contient les médias ordinaires. `PRIVATE_MEDIA_ROOT` contient notamment les justificatifs étudiants et doit être placé dans un espace privé non servi par le serveur web. Ne jamais ajouter `private_media` à `STATICFILES_DIRS`, ne pas créer de route publique qui expose ce dossier et vérifier les permissions d'accès avec un compte étudiant non autorisé.

Le stockage disque local de certains hébergeurs est éphémère. Choisir un stockage persistant pour les médias avant la production. Vérifier que les justificatifs de carte étudiante supprimés après décision ne sont pas conservés dans les sauvegardes ordinaires, conformément à la politique de conservation du projet.

## 6. Fichiers statiques

WhiteNoise sert les fichiers statiques collectés par :

```powershell
py manage.py collectstatic --noinput
```

Cette commande ne collecte pas les médias des utilisateurs.

## 7. Contrôles avant chaque mise en ligne

```powershell
py manage.py check
py manage.py check --deploy
py manage.py makemigrations --check --dry-run
py manage.py test
py manage.py collectstatic --noinput
```

Traiter tous les avertissements de `check --deploy`. Les avertissements dépendant du domaine, du certificat HTTPS ou de l'hébergeur ne peuvent être validés qu'une fois ces éléments configurés.

Après validation de la configuration, appliquer les migrations sur la base de l'environnement concerné :

```powershell
py manage.py migrate
```

Créer le compte administrateur avec :

```powershell
py manage.py createsuperuser
```

Ne jamais appliquer des migrations sur la base de production avant d'avoir une sauvegarde récente et vérifiée.

## 8. Sauvegardes et restauration

La cible définie dans le cahier des charges est : sauvegarde quotidienne conservée 30 jours, sauvegarde mensuelle conservée 12 mois, copie séparée et tests réguliers de restauration. La sauvegarde doit couvrir la base et les médias nécessaires, avec une règle spécifique pour ne pas conserver indûment les cartes étudiantes supprimées.

Ce lot ne configure pas de tâche automatique de sauvegarde : cela dépend du fournisseur MariaDB et de l'hébergement choisis. Mettre en place le mécanisme chez le fournisseur, documenter la restauration et réaliser un test réel sur une base séparée avant le lancement.

## 9. Démarrage WSGI

Sur un hébergement Linux compatible, le serveur WSGI peut être lancé avec :

```bash
gunicorn config.wsgi:application
```

Le port, le nombre de workers et le processus de démarrage doivent être adaptés aux consignes de l'hébergeur. Ne pas utiliser `runserver` comme serveur de production.

## 10. Limites de ce lot

Le lot prépare la configuration Django mais ne choisit pas l'hébergeur, ne crée pas les services externes, ne migre pas les données et ne réalise pas la mise en ligne. La production ne sera considérée comme prête qu'après validation des tests, de HTTPS, de la persistance des fichiers, des sauvegardes/restaurations et des accès privés.
