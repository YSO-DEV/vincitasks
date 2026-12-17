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

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline
