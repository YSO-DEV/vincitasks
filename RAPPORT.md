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

Dépôt : https://github.com/YSO-DEV/vincitasks (compte `YSO-DEV` uniquement). Les valeurs des secrets ne sont jamais recopiées ici (captures avec `--redact`).

### TP 3A – Chasse aux secrets et durcissement

#### Étape 1 – Inventaire des secrets
`gitleaks git -v` parcourt tout l'historique (30 commits). `bandit` a été lancé sur le code tel qu'il était **avant** l'étape 3 (commit `8d2be75`), puisque les secrets sont retirés du code actuel.

![gitleaks sur l'historique](docs/captures/j3-01-gitleaks-historique.png)
![gitleaks en CI sur l'historique complet](docs/captures/j3-02-ci-gitleaks-echec.png)

| Fichier et ligne | Règle gitleaks | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|
| `app/config.py:10` (commit `b609be9`) | `generic-api-key` | **Vrai secret** | Clé secrète d'accès au stockage, entropie 5,13, affectée à `STORAGE_SECRET_ACCESS_KEY` : elle donnerait accès au stockage. |
| `app/config.py:9` (commit `b609be9`) | `aws-access-token` | **Vrai secret** (valeur fictive du TP, traitée comme réelle) | Identifiant de clé d'accès au format `AKIA…`, associé à la clé secrète ci-dessus. Détecté par gitleaks 8.24.3 en CI ; la version locale 8.30.1 ne le signale plus (règle modifiée entre versions). |
| `app/config.py:8` | *(aucune)* | **Vrai secret non détecté** (faux négatif gitleaks) | `SECRET_KEY` de Flask : valeur lisible, entropie trop faible pour les règles génériques. Trouvée seulement par Bandit. |

Aucun faux positif n'est remonté (l'historique contient 30 commits, 71 Ko).

**Bandit** (code avant correction) :

![bandit avant correction](docs/captures/j3-03-bandit-avant.png)

| Alerte | Fichier | Sévérité |
|---|---|---|
| B105 `hardcoded_password_string` (SECRET_KEY) | `app/config.py:8` | Low |
| B105 `hardcoded_password_string` (STORAGE_SECRET_ACCESS_KEY) | `app/config.py:10` | Low |
| B104 `hardcoded_bind_all_interfaces` | `wsgi.py:6` | Medium |
| B608 `hardcoded_sql_expressions` | `app/routes.py:69` | Medium (confiance basse) |
| B506 `yaml_load` | `app/routes.py:77` | Medium |

**Les deux outils trouvent-ils les mêmes choses ? Non.** Ils ne cherchent pas la même chose :
- gitleaks lit le **contenu** (expressions régulières propres à chaque fournisseur + entropie) et parcourt **tout l'historique Git**, y compris les commits où le secret n'est plus dans le code. Il a trouvé la clé secrète et l'identifiant AKIA, mais pas `SECRET_KEY`.
- Bandit analyse l'**arbre syntaxique du code actuel** et repère des *noms de variables* évocateurs (`secret`, `password`, `token`) affectés à une chaîne : il a vu `SECRET_KEY` et `STORAGE_SECRET_ACCESS_KEY` (B105) mais pas l'identifiant `STORAGE_ACCESS_KEY_ID` (nom sans mot-clé), et il ne voit pas l'historique. En contrepartie il détecte des failles de code (SQL, YAML, bind) que gitleaks ignore.
Les deux outils sont donc complémentaires.

#### Étape 2 – Procédure de remédiation (si les secrets étaient réels)
1. **Révoquer d'abord** (dans l'heure, règle R1 : 24 h maximum) : désactiver la clé d'accès au stockage chez le fournisseur et en créer une nouvelle ; changer la `SECRET_KEY` (ce qui invalide les sessions signées). C'est la seule action qui supprime le risque : tant que la clé est valide, elle reste exploitable, que l'historique soit réécrit ou non.
2. **Prévenir** : le RSSI (incident de sécurité, délai R1), le responsable du produit, l'équipe qui détient le compte de stockage, et le DPO si des données personnelles étaient accessibles.
3. **Vérifier l'absence d'usage frauduleux** : journaux d'audit du fournisseur (accès et listages sur la période d'exposition, depuis le commit `b609be9`), alertes de facturation inhabituelles, connexions depuis des IP inconnues, objets créés ou modifiés ; comparer avec l'usage légitime. Conserver ces preuves (R10).
4. **Déployer les nouveaux secrets** (secret d'environnement GitHub, étape 3) puis redémarrer l'application, avant de nettoyer.
5. **Réécrire l'historique ?**
   - *Avantages* : le secret disparaît des clones futurs, des recherches et des outils d'analyse.
   - *Risques* : tous les SHA changent (tags, PR, déploiements, signatures), il faut un push forcé sur la branche protégée, tous les collaborateurs doivent recloner, et on peut casser la traçabilité exigée par l'audit.
   - *Ce que cela ne résout pas* : les clones et forks existants, les caches (PR fusionnées, vues GitHub), les sauvegardes et les journaux CI qui ont déjà copié le secret. Un secret exposé doit donc toujours être considéré comme compromis.
   - *Décision* : après révocation, la réécriture est **facultative**. Ici on ne la fait pas : on documente les empreintes révoquées dans `.gitleaksignore`.

#### Étape 3 – Externaliser les secrets
- `app/config.py` : chaque valeur est lue avec `os.environ.get("NOM", "")`.
- Secret d'environnement `SECRET_KEY` créé dans **Settings › Environments › production** (nouvelle valeur aléatoire) ; `scripts/deploy.sh` le transmet au conteneur (`-e SECRET_KEY`), via `env:` dans les jobs de déploiement en production et de rollback.
- Tests : `pytest` passe toujours (9 tests au moment de l'étape), et le déploiement en production avec le secret a réussi (PR #12).

#### Étape 4 – gitleaks en CI et en pre-commit
- `.github/workflows/security.yml` : job `secrets` avec `fetch-depth: 0` et `gitleaks/gitleaks-action`.
- **Le job échoue-t-il alors que les secrets sont retirés ? Cela dépend de l'événement.** Sur une pull request (et sur un push), l'action n'examine que les commits de la plage concernée : le job est **vert** (« 1 commits scanned »). Lancé à la main (`workflow_dispatch`) ou par `schedule`, il analyse **tout l'historique** (« 31 commits scanned ») et **échoue** avec 2 résultats, car les secrets restent dans le commit `b609be9` : retirer une valeur du code ne l'efface pas de l'historique. Il faut donc révoquer, puis lister les empreintes.
- `.gitleaksignore` : les deux empreintes (`generic-api-key` ligne 10 et `aws-access-token` ligne 9), avec un commentaire « révoqués le 2026-12-17 ». Après cet ajout, le job passe sur l'historique complet.
- `.pre-commit-config.yaml` (hook gitleaks v8.30.1) et `pre-commit install`. Un faux jeton `ghp_` suivi de 36 caractères est **refusé** (le commit n'a pas été créé, la branche de test a été supprimée) :

![pre-commit refuse un faux jeton](docs/captures/j3-04-precommit-refus.png)

- Secret Protection (secret scanning) et Push protection : **activés** :

![Secret scanning et push protection](docs/captures/j3-16-secret-protection.png)

#### Étape 5 – Durcissement des workflows
Dans `ci.yml`, `cd.yml`, `rollback.yml` et `security.yml` : `permissions: {}` au niveau du workflow puis droits par job (`contents: read`, `packages: write` pour la publication de l'image, `contents: write` uniquement pour la release, `security-events: write` uniquement pour le dépôt du SARIF) ; `persist-credentials: false` sur tous les `actions/checkout` (aucun job ne pousse de code) ; toutes les actions épinglées par SHA de commit complet avec la version en commentaire (par exemple `actions/checkout@11d5960… # v4.4.0`) ; aucune commande `run:` n'utilise directement `${{ github.event… }}` ni `${{ inputs… }}` : les valeurs passent par `env:`.

#### Étape 6 – Dependabot
`.github/dependabot.yml` : `pip`, `github-actions` et `docker`, fréquence hebdomadaire. Dependabot a ouvert des PR, **non fusionnées** :

![PR Dependabot](docs/captures/j3-17-dependabot.png)

### TP 3B – Pipeline de sécurité

#### Étape 7 – `security.yml`
Déclencheurs : push sur `main`, pull request vers `main`, `schedule` (`0 6 * * 1`), `workflow_dispatch`. Jobs en parallèle :

| Job | Outil | Bloquant |
|---|---|---|
| `SAST (Semgrep)` | `semgrep scan --config p/python --config p/owasp-top-ten --sarif` puis `upload-sarif` | Non (rapport) |
| `Bandit` | `bandit -r app wsgi.py --severity-level medium` | Oui |
| `SCA (pip-audit + Trivy)` | `pip-audit -r requirements.txt` puis Trivy `fs` (HIGH, CRITICAL, `ignore-unfixed`, `exit-code 1`) | Oui |
| `Image (Trivy + SBOM)` | `docker build`, SBOM CycloneDX archivé 90 jours, Trivy sur l'image (mêmes seuils) | Oui |

#### Étape 8 – Contrôles obligatoires et problèmes détectés
Le ruleset de `main` exige maintenant 7 contrôles : `Lint (ruff)`, `Tests (Python 3.11)`, `Tests (Python 3.12)`, `Secrets (gitleaks)`, `Bandit`, `SCA (pip-audit + Trivy)` et `Image (Trivy + SBOM)` (liste de contournement vide) :

![Ruleset](docs/captures/j3-15-ruleset.png)

Le workflow lancé sur le code de l'époque **échoue** (Bandit, SCA et Image rouges ; gitleaks et Semgrep verts) :

![Bandit en CI](docs/captures/j3-05-ci-bandit.png)
![pip-audit en CI](docs/captures/j3-06-ci-pip-audit.png)
![Trivy sur l'image](docs/captures/j3-07-ci-trivy-image.png)
![Code scanning](docs/captures/j3-08-code-scanning.png)

| Outil | Règle ou CVE | Fichier | Sévérité |
|---|---|---|---|
| Bandit / Semgrep | B608 / `tainted-sql-string` (injection SQL) | `app/routes.py:69` | Medium / error |
| Bandit / Semgrep | B506 / `avoid-pyyaml-load` (désérialisation, exécution de code) | `app/routes.py:77` | Medium (confiance haute) / error |
| Bandit / Semgrep | B104 / `avoid_app_run_with_bad_host` (écoute sur 0.0.0.0) | `wsgi.py:6` | Medium / warning |
| Semgrep | `dependabot-missing-cooldown` (×3) | `.github/dependabot.yml` | warning |
| pip-audit | Flask 3.0.3 : PYSEC-2026-2151 (corrigé en 3.1.3) | `requirements.txt` | non fournie par pip-audit |
| pip-audit | Werkzeug 3.0.3 : 7 avis (PYSEC-2026-1860, 2044, 2045, 2046, 2320, 3417, 4312), corrigés de 3.0.6 à 3.1.9 | `requirements.txt` | non fournie |
| pip-audit | Jinja2 3.1.4 : PYSEC-2026-1471, 1472, 1475 (corrigés en 3.1.5 / 3.1.6) | `requirements.txt` | non fournie |
| pip-audit | requests 2.31.0 : PYSEC-2026-1872, 1873, 2275 (corrigés de 2.32.0 à 2.33.0) | `requirements.txt` | non fournie |
| Trivy (image) | CVE-2026-136270 (libc-bin) | image `python:3.12-slim` | HIGH |
| Trivy (image) | CVE-2026-107494 et CVE-2026-124709 (libssl3t64, openssl, openssl-provider-legacy) | image | HIGH |
| Trivy (image) | CVE-2026-124851 (libzstd1) | image | HIGH |
| Trivy (image) | CVE-2026-150246 (login.defs, passwd) | image | HIGH |
| gitleaks | `generic-api-key`, `aws-access-token` | `app/config.py` (historique) | secrets |

Bilan : 11 vulnérabilités HIGH (0 CRITICAL) dans l'image, 25 avis dans 4 paquets Python, 3 failles de code. **`debug=True` dans `wsgi.py` n'est détecté ni par Bandit (B201 exige un import `flask` dans le même fichier) ni par Semgrep** : seul le test de non-régression le couvre (voir le bonus : règle Semgrep personnalisée). Le scan Trivy `fs` n'a pas été exécuté lors de ce premier passage, car l'étape `pip-audit` avait déjà fait échouer le job ; il tourne désormais avec `if: always()`.

### TP 3C – Remédiation, non-régression et conformité

#### Étape 9 – Corriger le code (branche `fix/securite`, PR #27)
Méthode : les tests de `tests/test_security.py` ont été écrits d'abord et lancés sur l'ancien code.

**Échec sur l'ancien code (5 tests rouges sur 8) :**

![pytest échoue](docs/captures/j3-09-pytest-echec.png)

| Faille | Test de non-régression | Correction |
|---|---|---|
| Injection SQL (`?q=' OR '1'='1` renvoyait toutes les tâches) | `test_recherche_injection_sql_ne_renvoie_rien` (+ `test_recherche_normale_fonctionne`) | requête paramétrée `LIKE ?` |
| Import YAML (`!!python/object/apply:os.system`) | `test_import_yaml_objet_python_refuse` (400, et aucune commande exécutée) ; `test_import_yaml_non_liste_refuse` ; `test_import_yaml_liste_valide` | `yaml.safe_load`, 400 si YAML invalide ou si ce n'est pas une liste de valeurs simples |
| Serveur de développement (`debug=True`, `0.0.0.0`) | `test_serveur_dev_sans_debug`, `test_serveur_dev_pas_sur_toutes_les_interfaces` (analyse de `wsgi.py`) | `debug=False`, hôte `127.0.0.1` par défaut (variable `HOST`) |
| Secrets en dur | `test_pas_de_secret_en_dur` | déjà corrigé à l'étape 3 (ce test passe dès le départ : il garde la non-régression) |

**Succès après correction (17 tests verts) :**

![pytest réussit](docs/captures/j3-11-pytest-succes.png)
![bandit propre](docs/captures/j3-12-bandit-apres.png)

Remarque : la première CI du commit « tests seuls » a été annulée par la règle de concurrence quand le commit de correction est arrivé ; la preuve de l'échec est donc la capture locale ci-dessus.

#### Étape 10 – Mise à jour des dépendances
`Flask 3.0.3 → 3.1.3`, `Werkzeug 3.0.3 → 3.1.9`, `Jinja2 3.1.4 → 3.1.6`, `requests 2.31.0 → 2.34.2`. Les 17 tests passent en Python 3.11 et 3.12, et `pip-audit` ne remonte plus rien :

![pip-audit propre](docs/captures/j3-13-pip-audit-apres.png)

Pour l'image, le `Dockerfile` applique `apt-get upgrade` (les 11 CVE HIGH avaient un correctif Debian) : Trivy est vert. Les PR Dependabot de montée majeure (gunicorn 27, pytest 9, ruff 0.17, actions v7, Python 3.13) **ne sont pas fusionnées** : elles demandent une validation séparée. Les alertes Semgrep sur Dependabot sont corrigées avec `cooldown: default-days: 7`.

#### Étape 11 – Exception documentée
`.trivyignore` ne contient **aucune exception active** (toutes les vulnérabilités corrigeables sont corrigées). Il documente le format attendu avec un exemple **fictif et commenté** : identifiant `CVE-0000-00000`, justification, validé par, date de création et expiration à 30 jours maximum (`exp:2027-01-16`), règle R8.

#### Résultat final du pipeline
Tous les contrôles sont verts sur `main` et le déploiement en production a été approuvé et réussi :

![Security sur main](docs/captures/j3-14-run-securite-main.png)
![SBOM](docs/captures/j3-18-sbom.png)
![Alertes de code scanning corrigées](docs/captures/j3-19-code-scanning-apres.png)

#### Étape 12 – Matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| R1 – aucun secret, révocation sous 24 h | gitleaks (CI + hook pre-commit), push protection | `security.yml` job `secrets` (historique complet sur `schedule`/`workflow_dispatch`, plage de commits sur PR/push) ; pre-commit local | journaux du job, SARIF, captures j3-01/02/04/16 | Les valeurs restent dans l'historique (masquées par `.gitleaksignore`, pas supprimées) ; la révocation sous 24 h est **manuelle** ; le hook local est contournable (`--no-verify`) ; faux négatif constaté sur `SECRET_KEY`. |
| R2 – revue par une personne distincte + approbation tracée | ruleset (PR obligatoire, checks), environnement `production` avec relecteur requis | ruleset de `main` ; job `deploy-production` | historique des PR, approbation de déploiement avec commentaire | **Non respectée en travail individuel** : 0 revue exigée et l'auteur approuve son propre déploiement. Proposition : binôme, 1 revue obligatoire, `CODEOWNERS`, interdire l'auto-approbation. |
| R3 – pas de vulnérabilité haute/critique corrigeable en production | pip-audit, Trivy `fs` et `image` (HIGH, CRITICAL, `ignore-unfixed`) | `security.yml` jobs `sca` et `image`, obligatoires | journaux, tableau de l'étape 8 | `ignore-unfixed` masque les failles sans correctif ; le déploiement (`cd.yml`) ne dépend pas de `security.yml` ; une CVE publiée après le scan n'est vue qu'au prochain passage (planifié le lundi). |
| R4 – analyse de sécurité du code, moyenne ou plus bloquante | Bandit (bloquant) et Semgrep (rapport SARIF) | `security.yml` jobs `bandit` et `sast` | journaux, onglet Code scanning (j3-08, j3-19) | Semgrep n'est **pas bloquant** (demandé par le TP) : partiellement couvert. Ni Bandit ni Semgrep n'ont vu `debug=True`. Proposition : `semgrep --error` et règle personnalisée. |
| R5 – image minimale, non-root, analysée avant publication | base `python:3.12-slim`, build multi-étapes, `USER 10001`, Trivy sur l'image | `Dockerfile` ; `security.yml` job `image` | `Dockerfile`, journaux Trivy, tailles (222 Mo contre 1,64 Go) | L'analyse tourne avant la fusion mais **ne conditionne pas la publication** de `cd.yml` ; l'image publiée n'est pas rescannée ; base non épinglée par digest. |
| R6 – SBOM conservé pour chaque version | Trivy (CycloneDX) | `security.yml` job `image` | artefact `sbom-cyclonedx`, 90 jours (j3-18) | Produit à chaque passage mais **non rattaché à la release** : l'artefact expire après 90 jours. Proposition : le joindre à la release GitHub. |
| R7 – moindre privilège, secrets dans un coffre | `permissions: {}` + droits par job, `persist-credentials: false`, actions épinglées par SHA, secrets d'environnement | les 4 workflows ; environnement `production` | fichiers `.github/workflows/*.yml`, liste des secrets | Les secrets GitHub ne sont pas un coffre dédié : **partiellement couvert**. Proposition : gestionnaire de secrets (Vault, cloud) avec OIDC. Les actions restent à tenir à jour (Dependabot). |
| R8 – dérogations justifiées, validées par le RSSI, 30 jours | format documenté dans `.trivyignore` (expiration `exp:`) | `.trivyignore`, `.gitleaksignore` | fichiers et historique Git | Aucun contrôle automatique de la durée ni de la validation RSSI ; `.gitleaksignore` n'a pas de date d'expiration. Proposition : un script de CI qui échoue si une exception dépasse 30 jours. |
| R9 – tests de sécurité dynamiques en recette | **aucun** | — | — | **Non couverte.** Proposition : scan OWASP ZAP (baseline) contre l'environnement de recette avant le job de production (prévu au jour 4). |
| R10 – journaux et preuves conservés 90 jours | rétention des artefacts et journaux Actions (90 jours, vérifié par l'API) | paramètres du dépôt ; `upload-artifact` (`retention-days: 90`) | réponse de l'API (`days: 90`), artefacts | 90 jours est le maximum autorisé et ce n'est pas une garantie d'archivage (suppression possible par un administrateur). Proposition : exporter les preuves vers un stockage d'archive. |

#### Bonus
Non réalisés (CodeQL, signature cosign, règle Semgrep personnalisée) ; la règle personnalisée interdisant `debug=True` est la suite logique du constat sur Bandit et Semgrep.

<!-- ## Jour 4 – DAST, non-régression, performance du pipeline -->
