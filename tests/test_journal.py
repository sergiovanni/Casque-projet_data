"""Journal du test utilisateur : POST /ask écrit dans logs/sessions.jsonl, scripts/resume_logs.py le résume."""

import json
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import api
import config
import rag

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import resume_logs  # noqa: E402


@pytest.fixture
def journal(monkeypatch, tmp_path):
    """Faux LLM, pas de base vectorielle, journal dans un dossier temporaire."""
    monkeypatch.setattr(rag, "chat", lambda messages, temperature=0.2, json_mode=False, max_tokens=None: "Cinq jours ouvrés.")
    monkeypatch.setattr(rag, "search", lambda question, top_k, entreprise=None: [])
    chemin = tmp_path / "logs" / "sessions.jsonl"
    monkeypatch.setattr(config, "LOGS_PATH", chemin)
    return chemin


def lignes(chemin: Path) -> list[dict]:
    return [json.loads(l) for l in chemin.read_text(encoding="utf-8").splitlines()]


def test_ask_ecrit_une_ligne_par_appel(journal):
    client = TestClient(api.app)
    client.post("/ask", json={"question": "Quel est le délai pour un échantillon standard ?"})
    client.post("/ask", json={"question": "Et pour un échantillon sur mesure ?"})
    entrees = lignes(journal)
    assert len(entrees) == 2
    e = entrees[0]
    assert e["question"] == "Quel est le délai pour un échantillon standard ?"
    assert e["reponse"] == "Cinq jours ouvrés."
    assert isinstance(e["temps_s"], float) and e["date"].startswith("20")
    assert isinstance(e["sources"], list) and all(isinstance(s, str) for s in e["sources"])


def test_ask_en_erreur_est_journalise(journal, monkeypatch):
    def ollama_en_panne(*args, **kwargs):
        raise ConnectionError("Ollama injoignable")

    monkeypatch.setattr(rag, "chat", ollama_en_panne)
    assert TestClient(api.app).post("/ask", json={"question": "Bonjour"}).status_code == 502
    e = lignes(journal)[0]
    assert e["reponse"] is None and "Ollama" in e["erreur"]


def test_resume_logs_compte_les_questions_sans_reponse(tmp_path):
    chemin = tmp_path / "sessions.jsonl"
    chemin.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in [
        {"date": "2026-12-01T09:00:00", "question": "Délai ?", "reponse": "5 jours ouvrés.", "temps_s": 10.0},
        {"date": "2026-12-01T09:01:00", "question": "CA de Symrise ?",
         "reponse": "Je n'ai pas cette information dans les documents.", "temps_s": 20.0},
        {"date": "2026-12-01T09:02:00", "question": "Bonjour", "reponse": None, "erreur": "Erreur Ollama", "temps_s": 30.0},
    ]) + "\nligne abîmée\n", encoding="utf-8")
    r = resume_logs.resumer(resume_logs.lire_journal(chemin))
    assert r["questions"] == 3
    assert r["temps_moyen_s"] == 20.0 and r["temps_max_s"] == 30.0
    assert r["erreurs"] == 1
    assert [e["question"] for e in r["sans_reponse"]] == ["CA de Symrise ?", "Bonjour"]
