"""Tests de non-régression de sécurité (TP Jour 3, étape 9)."""
import ast
import pathlib
import re

RACINE = pathlib.Path(__file__).resolve().parent.parent


def test_recherche_injection_sql_ne_renvoie_rien(client):
    client.post("/tasks", json={"title": "Alpha"})
    client.post("/tasks", json={"title": "Bravo"})
    resp = client.get("/tasks/search", query_string={"q": "' OR '1'='1"})
    assert resp.status_code == 200
    assert resp.get_json() == []


def test_recherche_normale_fonctionne(client):
    client.post("/tasks", json={"title": "Alpha"})
    client.post("/tasks", json={"title": "Bravo"})
    resp = client.get("/tasks/search", query_string={"q": "lph"})
    assert [t["title"] for t in resp.get_json()] == ["Alpha"]


def test_import_yaml_objet_python_refuse(client, tmp_path):
    temoin = tmp_path / "execute"
    charge = f'!!python/object/apply:os.system ["touch {temoin}"]'
    resp = client.post("/tasks/import", data=charge)
    assert resp.status_code == 400
    assert not temoin.exists(), "le document YAML a exécuté une commande"


def test_import_yaml_liste_valide(client):
    resp = client.post("/tasks/import", data="- Écrire\n- Relire\n")
    assert resp.status_code == 201
    assert resp.get_json()["imported"] == 2


def test_import_yaml_non_liste_refuse(client):
    assert client.post("/tasks/import", data="a: 1\n").status_code == 400
    assert client.post("/tasks/import", data="- [1, 2]\n").status_code == 400


def _appel_run():
    arbre = ast.parse((RACINE / "wsgi.py").read_text())
    return [
        n for n in ast.walk(arbre)
        if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "run"
    ]


def test_serveur_dev_sans_debug():
    for appel in _appel_run():
        for mot in appel.keywords:
            if mot.arg == "debug":
                assert not (isinstance(mot.value, ast.Constant) and mot.value.value is True)


def test_serveur_dev_pas_sur_toutes_les_interfaces():
    for appel in _appel_run():
        for mot in appel.keywords:
            if mot.arg == "host":
                assert not (isinstance(mot.value, ast.Constant) and mot.value.value == "0.0.0.0")


def test_pas_de_secret_en_dur():
    valeur = r"[\"'][^\"']+[\"']"
    motif = re.compile(rf"(AKIA[0-9A-Z]{{12,}}|(SECRET|PASSWORD|TOKEN)\w*\s*=\s*{valeur})", re.I)
    for fichier in (RACINE / "app").glob("*.py"):
        assert not motif.search(fichier.read_text()), fichier.name
