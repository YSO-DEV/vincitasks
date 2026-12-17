![CI](https://github.com/YSO-DEV/vincitasks/actions/workflows/ci.yml/badge.svg)

# VinciTasks

API de gestion de tâches utilisée comme fil rouge du module **CI/CD – M1** (Mastère DevOps, Sup de Vinci 2026-2027).

## Lancer en local

```bash
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest                           # tests
ruff check .                     # analyse de style
python wsgi.py                   # API sur http://localhost:8000
```

## Points d'entrée

| Méthode | Route | Rôle |
|---|---|---|
| GET | /health | État et version de l'application |
| GET | /tasks | Liste des tâches |
| POST | /tasks | Crée une tâche `{"title": "..."}` |
| GET | /tasks/<id> | Détail d'une tâche |
| POST | /tasks/<id>/done | Marque une tâche comme terminée |
| GET | /tasks/search?q= | Recherche par titre |
| POST | /tasks/import | Import YAML d'une liste de titres |

## Champ priorité

`POST /tasks` accepte `"priority"` (`basse`, `normale` ou `haute`, défaut `normale`) ; toute autre valeur renvoie 400.

## Conteneur

    docker build --build-arg APP_VERSION=0.0.1-local -t vincitasks:local .
    docker run -d -p 8000:8000 vincitasks:local     # API sur http://localhost:8000

Les images sont publiées sur `ghcr.io` (tags `sha-xxxxxxx` et `X.Y.Z`) ; la production se restaure avec le workflow **Rollback production**.
