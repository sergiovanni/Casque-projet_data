"""Marques réelles du prototype : data/marques.json et routes GET /marques, GET /marques/{id} (sans IA, sans Ollama)."""

import json

import pytest
from fastapi.testclient import TestClient

import api
import config

MARQUES = json.loads(config.MARQUES_PATH.read_text(encoding="utf-8"))["marques"]

# Champs « réel » qui n'ont PAS encore de source dans marques.json (constat du 2 décembre 2026).
# À sourcer par l'équipe Data ; cette liste ne doit pas s'allonger.
REEL_SANS_SOURCE_CONNUS = {
    ("endro", "vue_ensemble.secteur"), ("endro", "vue_ensemble.positionnement"),
    ("la-canopee", "vue_ensemble.secteur"), ("la-canopee", "vue_ensemble.positionnement"),
    ("laboratoires-de-biarritz", "vue_ensemble.secteur"), ("laboratoires-de-biarritz", "vue_ensemble.positionnement"),
}


@pytest.fixture
def client():
    return TestClient(api.app)


def champs_reels(objet, chemin=""):
    """Tous les objets dont le statut est exactement « réel », avec leur chemin."""
    if isinstance(objet, dict):
        if objet.get("statut") == "réel":
            yield chemin, objet
        for cle, valeur in objet.items():
            yield from champs_reels(valeur, f"{chemin}.{cle}" if chemin else cle)
    elif isinstance(objet, list):
        for i, valeur in enumerate(objet):
            yield from champs_reels(valeur, f"{chemin}[{i}]")


def test_liste_des_9_marques(client):
    r = client.get("/marques")
    assert r.status_code == 200
    liste = r.json()
    assert len(liste) == 9
    assert len({m["id"] for m in liste}) == 9


def test_endro_est_premier_et_la_liste_est_triee(client):
    liste = client.get("/marques").json()
    assert liste[0]["id"] == "endro" and liste[0]["score"] == 68 and liste[0]["rang"] == 1
    scores = [m["score"] for m in liste]
    assert scores == sorted(scores, reverse=True)
    assert [m["rang"] for m in liste] == list(range(1, 10))


def test_filtre_francaises(client):
    liste = {m["id"]: m for m in client.get("/marques").json()}
    assert liste["madara"]["dans_filtre_francaises"] is False
    assert sum(m["dans_filtre_francaises"] for m in liste.values()) == 8


def test_fiche_servie_telle_quelle(client):
    r = client.get("/marques/endro")
    assert r.status_code == 200
    assert r.json() == next(m for m in MARQUES if m["id"] == "endro")


def test_marque_inconnue(client):
    assert client.get("/marques/nexiste-pas").status_code == 404


@pytest.mark.parametrize("marque", MARQUES, ids=[m["id"] for m in MARQUES])
def test_chaque_champ_reel_a_une_source(marque):
    sans_source = {(marque["id"], chemin) for chemin, champ in champs_reels(marque) if not champ.get("sources")}
    inattendus = sans_source - REEL_SANS_SOURCE_CONNUS
    assert not inattendus, f"champ(s) « réel » sans source : {sorted(inattendus)}"


def test_les_sources_ont_titre_url_et_date():
    for marque in MARQUES:
        for chemin, champ in champs_reels(marque):
            for source in champ.get("sources", []):
                assert source["titre"] and source["url"].startswith("http") and source["consulte_le"], (marque["id"], chemin)
