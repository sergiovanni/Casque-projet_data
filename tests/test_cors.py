"""Tests du CORS : quelles origines (adresses de front) peuvent appeler l'API depuis un navigateur."""

import importlib

import pytest
from fastapi.testclient import TestClient

import api
import config


def origine_acceptee(client, origine):
    """Vrai si l'API renvoie l'en-tête CORS qui autorise cette origine."""
    r = client.get("/prompts", headers={"Origin": origine})
    return r.headers.get("access-control-allow-origin") == origine


@pytest.fixture
def client_avec_cors_origins(monkeypatch):
    """Recharge config et api avec CORS_ORIGINS défini, puis remet tout comme avant."""
    monkeypatch.setenv("CORS_ORIGINS", "https://copilot.exemple.fr, https://autre-front.fr")
    importlib.reload(config)
    importlib.reload(api)
    yield TestClient(api.app)
    monkeypatch.delenv("CORS_ORIGINS")
    importlib.reload(config)
    importlib.reload(api)


def test_localhost_accepte_par_defaut():
    client = TestClient(api.app)
    assert origine_acceptee(client, "http://localhost:5500")
    assert origine_acceptee(client, "http://127.0.0.1:8000")
    assert origine_acceptee(client, "null")  # index.html ouvert en double-clic


def test_origine_exterieure_refusee_par_defaut():
    client = TestClient(api.app)
    assert not origine_acceptee(client, "https://copilot.exemple.fr")
    assert not origine_acceptee(client, "http://localhost.evil.com")


def test_origine_passee_par_cors_origins_acceptee(client_avec_cors_origins):
    assert config.CORS_ORIGINS == ["https://copilot.exemple.fr", "https://autre-front.fr"]
    assert origine_acceptee(client_avec_cors_origins, "https://copilot.exemple.fr")
    assert origine_acceptee(client_avec_cors_origins, "https://autre-front.fr")
    # localhost reste accepté, une origine non listée reste refusée
    assert origine_acceptee(client_avec_cors_origins, "http://localhost:5500")
    assert not origine_acceptee(client_avec_cors_origins, "https://evil.com")
