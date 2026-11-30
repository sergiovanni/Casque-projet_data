"""Résume le journal du test utilisateur (logs/sessions.jsonl, une ligne JSON par appel à POST /ask).

Usage (depuis la racine du dépôt) :
    python scripts/resume_logs.py                          # lit logs/sessions.jsonl
    python scripts/resume_logs.py --fichier autre.jsonl
    python scripts/resume_logs.py --depuis 2026-12-01      # seulement les appels de ce jour et après

Affiche : nombre de questions, temps moyen et maximum, et la liste des questions sans réponse
(erreur de l'API, ou réponse « Je n'ai pas cette information »).
"""

import argparse
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))  # pour importer config.py et knowledge.py depuis le dossier scripts/

import config  # noqa: E402
import knowledge  # noqa: E402

# Formules par lesquelles l'assistant dit qu'il ne sait pas (comparées sans accents ni majuscules)
REFUS = ("je n ai pas cette information", "je ne dispose pas de cette information", "i don t have this information")


def lire_journal(chemin: Path) -> list[dict]:
    """Lit le journal ligne par ligne. Une ligne abîmée est ignorée au lieu de tout bloquer."""
    entrees = []
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        if ligne.strip():
            try:
                entrees.append(json.loads(ligne))
            except json.JSONDecodeError:
                continue
    return entrees


def sans_reponse(entree: dict) -> bool:
    """Vrai si l'API a échoué ou si l'assistant a répondu qu'il n'avait pas l'information."""
    if entree.get("erreur") or not entree.get("reponse"):
        return True
    reponse = knowledge.normalize(entree["reponse"])
    return any(refus in reponse for refus in REFUS)


def resumer(entrees: list[dict]) -> dict:
    temps = [e["temps_s"] for e in entrees if isinstance(e.get("temps_s"), (int, float))]
    return {
        "questions": len(entrees),
        "temps_moyen_s": round(sum(temps) / len(temps), 1) if temps else None,
        "temps_max_s": round(max(temps), 1) if temps else None,
        "erreurs": sum(1 for e in entrees if e.get("erreur")),
        "sans_reponse": [e for e in entrees if sans_reponse(e)],
    }


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--fichier", default=str(config.LOGS_PATH))
    parser.add_argument("--depuis", help="date AAAA-MM-JJ : ignore les appels plus anciens")
    args = parser.parse_args()

    chemin = Path(args.fichier)
    if not chemin.exists():
        print(f"Aucun journal trouvé ({chemin}) : aucune question n'a encore été posée à /ask.")
        return
    entrees = lire_journal(chemin)
    if args.depuis:
        entrees = [e for e in entrees if e.get("date", "") >= args.depuis]

    r = resumer(entrees)
    print(f"Journal : {chemin}")
    print(f"Questions posées      : {r['questions']}")
    print(f"Temps moyen           : {r['temps_moyen_s']} s")
    print(f"Temps maximum         : {r['temps_max_s']} s")
    print(f"Erreurs de l'API      : {r['erreurs']}")
    print(f"Questions sans réponse : {len(r['sans_reponse'])}")
    for e in r["sans_reponse"]:
        motif = f"erreur : {e['erreur']}" if e.get("erreur") else "l'assistant n'a pas l'information"
        print(f"  - [{e.get('date', '?')}] {e.get('question', '?')}  ({motif})")


if __name__ == "__main__":
    main()
