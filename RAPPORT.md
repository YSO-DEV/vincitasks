# Rapport de TP – CI/CD M1

Nom(s) : YSO-DEV
Dépôt : https://github.com/YSO-DEV/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Règles activées et justification

| Règle | Risque couvert |
|---|---|
| Cible : branche par défaut `main`, statut Active | Les règles s'appliquent à la branche de production et sont réellement appliquées. |
| Restrict deletions | Empêche la suppression accidentelle ou malveillante de `main` et de son historique. |
| Block force pushes | Empêche de réécrire l'historique et d'effacer la trace d'un changement. |
| Require a pull request before merging | Plus de code poussé sans revue ni test (cause des deux incidents du mois dernier). |
| Approbations requises : 0 (travail seul : GitHub interdit d'approuver sa propre PR, relecture par commentaire) | Un second regard avant toute fusion. |
| Dismiss stale approvals | Une approbation ne couvre pas du code ajouté après coup. |
| Require review from Code Owners | La personne responsable du fichier doit relire (sans objet seul). |
| Require conversation resolution | Aucun commentaire de relecture ne reste ignoré. |
| Bypass list vide | Personne, administrateur compris, ne contourne les règles. |
| Require status checks (`Lint (ruff)`, `Tests (Python 3.11)`, `Tests (Python 3.12)`) | Aucune fusion si le lint ou les tests échouent : le pipeline devient obligatoire. |
| Require branches to be up to date | Le code est testé avec la dernière version de `main`, pas avec une base périmée. |

### Preuve du refus de push direct
![Push direct refusé sur main](docs/captures/05-push-refuse.png)
### Vérifications locales
![pytest sur le code de départ](docs/captures/01-pytest-depart.png)![ruff sur le code de départ](docs/captures/02-ruff-depart.png)![pytest avec le champ priorité](docs/captures/06-pytest-priorite.png)![ruff avec le champ priorité](docs/captures/07-ruff-priorite.png)
### Pull Request « priorité »
Branche `feat/priorite-taches`, commits conventionnels (`feat: ajout du champ priorite`, `test: ajout des tests de priorité`), 3 tests ajoutés, relecture du binôme avec commentaire avant approbation.

### Durées du pipeline

| Mesure | Valeur (secondes) |
|---|---|
| Durée totale du job (premier pipeline) | 9 |
| Étape `pip install` (premier pipeline) | 4 |
| `pip install` sans cache (job Python 3.12, étape 10) | 3 |
| `pip install` avec cache, premier passage | 3 |
| `pip install` avec cache, second passage | 3 |
| Durée du job Python 3.12 avec cache chaud | 13 |

Le premier passage avec cache remplit le cache (aucun gain) ; le second le restaure, d'où la baisse de l'étape `pip install`.

### Test cassé volontairement
![Ligne de log qui indique la cause de l'échec](docs/captures/08-ci-echec.png)
Temps écoulé entre le push et la connaissance de l'échec : **28 s**. Cette durée est importante car l'auteur est encore dans le contexte de son changement : plus le retour est rapide, moins la correction coûte cher et moins le code défectueux a le temps d'être intégré par les autres.

### Checks obligatoires et blocage d'une PR en échec
![Checks obligatoires dans le ruleset](docs/captures/09-ruleset-checks.png)![Checks de la PR en échec](docs/captures/12-pr-checks-echec.png)![État de fusion : BLOCKED](docs/captures/13-pr-bloquee.png)![Fusion refusée par GitHub](docs/captures/14-merge-refuse.png)
### Difficultés rencontrées
- Un check n'apparaît dans la liste des checks obligatoires qu'après sa première exécution : le ruleset est complété une fois le pipeline passé une première fois.
- Avec une approbation obligatoire et une bypass list vide, chaque PR attend la relecture du binôme.
- L'étape `concurrency` est ajoutée en dernier pour ne pas annuler les exécutions mesurées.

## Jour 2 – Build, versionnement et déploiement continu
<!-- j2:all -->

### Dockerfile
Multi-stage (étape `build` : dépendances dans `/install`, image finale : seulement ce résultat), base `python:3.12-slim`, utilisateur non root UID 10001, gunicorn sur le port 8000, argument `APP_VERSION` recopié dans l'environnement, base SQLite dans `/tmp`, `HEALTHCHECK` sur `/health`. `requirements.txt` est copié et installé avant le code pour profiter du cache des couches.

![Build de l'image](docs/captures/j2-01-docker-build.png)![Test local : /health et uid=10001](docs/captures/j2-02-docker-run.png)
### Tailles d'image

| Image | Taille |
|---|---|
| `python:3.12-slim` (multi-stage) | 222 Mo |
| `python:3.12` (image complète) | 1642 Mo |

![docker images](docs/captures/j2-03-tailles-images.png)
### Tag et digest
Digest de l'image 1.0.0 : `sha256:773584a6c41d179f80182a92d3f6cadbb43488a70c4c26a4e6f6d25bc4eb674b`

Un tag (`1.0.0`) est une étiquette modifiable : on peut la déplacer vers une autre image, donc elle ne garantit pas le contenu. Un digest (`sha256:...`) est l'empreinte du contenu de l'image : il est immuable, d'où le déploiement par digest.

### Publication, environnements et permissions
Le job `image` n'a que `contents: read` et `packages: write` ; les jobs de déploiement `contents: read` et `packages: read` ; le job `release` `contents: write`. Aucun secret en clair : authentification GHCR par `GITHUB_TOKEN`. Tags publiés : `sha-xxxxxxx` et semver, avec cache de build `type=gha`.

![Environnements recette et production](docs/captures/j2-05-environnements.png)
- **recette** : aucune règle, branches autorisées `main` et tags `v*`.
- **production** : relecteur obligatoire (`YSO-DEV`), auto-approbation interdite en binôme, mêmes branches autorisées.

### Processus complet
![Attente d'approbation de la production](docs/captures/j2-07-attente-approbation.png)![Page du run en attente](docs/captures/j2-07-attente-approbation-web.png)![Résumé du déploiement](docs/captures/j2-07-resume-web.png)
### Release v1.1.0
![Release v1.1.0](docs/captures/j2-09-release.png)
La v1.1.0 est un incrément **mineur** (semver : `MAJOR.MINOR.PATCH`) : elle ajoute des fonctionnalités rétrocompatibles (le champ `priority` est optionnel, valeur par défaut `normale`, les clients existants ne cassent pas) sans changement incompatible (qui imposerait une version majeure) et ce n'est pas un simple correctif (patch).

### Retour arrière : incident sur la 1.1.0
- Heure de la décision : 11:20:44
- Heure du test de fumée réussi : 11:21:30
- **Temps de restauration mesuré : 46 s** (dont l'attente de l'approbation en production).

![Rollback : attente d'approbation](docs/captures/j2-10-attente-approbation.png)![Rollback : résultat](docs/captures/j2-10-resultat.png)
Deux idées pour le réduire : (1) prévenir l'approbateur d'astreinte automatiquement (notification dès le lancement) ou prévoir un relecteur de secours, car l'approbation humaine est la part principale du délai ; (2) ne pas reconstruire ni retirer l'image : tirer une image déjà vérifiée et préchauffer le cache, et lancer le rollback en un clic depuis un runbook.
## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
