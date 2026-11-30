"""Régénère openapi.json (contrat d'API pour la Tech) à partir de l'application FastAPI.

Le schéma est produit par `api.app.openapi()` : pas besoin de lancer le serveur ni Ollama.

Usage (depuis la racine du dépôt) :
    python scripts/export_openapi.py              # écrit openapi.json à la racine
    python scripts/export_openapi.py --check      # vérifie seulement que openapi.json est à jour
"""

import argparse
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))  # pour pouvoir importer api.py depuis le dossier scripts/

import api  # noqa: E402  (import après la modification de sys.path)

CHEMIN = RACINE / "openapi.json"


def schema_en_texte() -> str:
    """Le schéma OpenAPI en JSON lisible (accents conservés, indentation de 2 espaces)."""
    return json.dumps(api.app.openapi(), ensure_ascii=False, indent=2) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="ne rien écrire, échouer si openapi.json n'est pas à jour")
    args = parser.parse_args()

    nouveau = schema_en_texte()
    if args.check:
        actuel = CHEMIN.read_text(encoding="utf-8") if CHEMIN.exists() else ""
        if json.loads(actuel or "{}") != json.loads(nouveau):
            print("openapi.json n'est pas à jour : lance python scripts/export_openapi.py")
            sys.exit(1)
        print("openapi.json est à jour.")
        return

    CHEMIN.write_text(nouveau, encoding="utf-8")
    routes = len(api.app.openapi()["paths"])
    print(f"openapi.json écrit ({routes} routes) : {CHEMIN}")


if __name__ == "__main__":
    main()
