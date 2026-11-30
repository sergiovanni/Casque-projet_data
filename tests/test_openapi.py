"""Le contrat d'API versionné (openapi.json) doit correspondre à l'application.

Si ce test échoue après une modification de api.py : lancer `python scripts/export_openapi.py`
puis prévenir la Tech que le contrat a changé.
"""

import json
from pathlib import Path

import api

RACINE = Path(__file__).resolve().parent.parent


def test_openapi_json_a_jour():
    fichier = json.loads((RACINE / "openapi.json").read_text(encoding="utf-8"))
    assert fichier == api.app.openapi(), "openapi.json est périmé : lancer python scripts/export_openapi.py"


def test_chaque_route_est_documentee_dans_api_md():
    """Chaque route du schéma a un exemple curl dans API.md."""
    doc = (RACINE / "API.md").read_text(encoding="utf-8")
    for chemin, methodes in api.app.openapi()["paths"].items():
        for methode in methodes:
            titre = f"### `{methode.upper()} {chemin}`"
            assert titre in doc, f"{titre} manque dans API.md"
