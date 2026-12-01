"""Contrôle du fichier data/questions_strategiques.json (sans Ollama)."""

import json
from pathlib import Path

import pytest

import knowledge

RACINE = Path(__file__).resolve().parent.parent
FICHIER = RACINE / "data" / "questions_strategiques.json"
QUESTIONS = json.loads(FICHIER.read_text(encoding="utf-8"))["questions"]


def test_vingt_questions():
    assert len(QUESTIONS) == 20


def test_ids_uniques():
    ids = [q["id"] for q in QUESTIONS]
    assert len(ids) == len(set(ids))


@pytest.fixture(scope="module")
def story() -> str:
    # Sans accents ni majuscules ; les espaces autour permettent de chercher des mots entiers.
    return " " + knowledge.normalize((RACINE / "story.txt").read_text(encoding="utf-8")) + " "


@pytest.mark.parametrize("q", QUESTIONS, ids=[q["id"] for q in QUESTIONS])
def test_mots_cles_presents_dans_story(q, story):
    manquants = [m for m in q["doit_contenir"] if f" {knowledge.normalize(m)} " not in story]
    assert not manquants, f"{q['id']} : absents de story.txt : {manquants}"
