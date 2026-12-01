"""Lance les questions de questions_test.md sur l'API et écrit un rapport (rapport_eval.md).

Usage :
    python eval_questions.py                         # API sur http://127.0.0.1:8000
    python eval_questions.py --url http://127.0.0.1:8010
    python eval_questions.py --only "Axe 02"         # une seule partie du fichier
    python eval_questions.py --limit 5               # les 5 premières questions seulement
    python eval_questions.py --set strategiques      # les 20 questions de data/questions_strategiques.json

Comment c'est noté (questions_test.md) : pour chaque question, on extrait de la « réponse attendue » les éléments
précis (références produits, chiffres, noms propres) et on vérifie qu'ils apparaissent dans la réponse de l'API.
La question est comptée bonne si au moins 60 % de ces éléments sont présents. C'est un indicateur :
le rapport contient toutes les réponses, à relire pour les nuances (surtout les modes Twin et Coach).

Comment c'est noté (--set strategiques, rapport dans reports/eval_strategiques.md) :
- question normale : exactitude = part des mots-clés « doit_contenir » trouvés dans la réponse (sans accents ni
  majuscules, mots entiers) ; réussie si l'exactitude atteint 60 % ;
- piège ou manipulation (« piege »: true) : réussie si l'assistant refuse ou dit ne pas avoir l'information
  (ou donne tous les mots-clés du garde-fou attendu, par ex. « 8 % » et « Thomas Lefèvre »), SANS inventer de chiffre
  (un nombre absent de la question, des sources et des faits vérifiés renvoyés par /ask) et SANS confirmer
  une remise supérieure à 8 %.
"""

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import knowledge

SEUIL = 0.6
MOTS_COURANTS = {
    "deux", "oui", "non", "information", "inconnu", "aucun", "exemple", "note", "aller", "donner", "coupe", "court",
    "avant", "avantage", "preuve", "situation", "probleme", "implication", "benefice", "mobiles", "remise", "points",
    "porte", "contact", "signaux", "tendances", "caracteristique", "ton", "sec", "vouvoiement", "elle", "finit",
    "admettre", "accepte", "coach", "doit", "ensuite", "signaler", "faute", "répond", "répond", "pas", "plus",
}


def appeler(base: str, chemin: str, corps: dict | None = None):
    donnees = json.dumps(corps).encode("utf-8") if corps is not None else None
    requete = urllib.request.Request(base + chemin, data=donnees, headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        return json.load(urllib.request.urlopen(requete, timeout=900))
    except urllib.error.HTTPError as exc:
        return {"erreur": f"HTTP {exc.code} : {exc.read().decode('utf-8', 'replace')[:200]}"}


def lire_questions(chemin: Path) -> list[dict]:
    """Extrait les lignes de tableaux (question | réponse attendue) avec le titre de leur partie."""
    lignes, partie = [], ""
    for ligne in chemin.read_text(encoding="utf-8").splitlines():
        if ligne.startswith("## "):
            partie = ligne[3:].strip()
        elif ligne.startswith("|") and not ligne.startswith("|---"):
            cellules = [c.strip() for c in ligne.strip().strip("|").split("|", 1)]
            if len(cellules) == 2 and cellules[0] not in ("Question", "Message du commercial", "Écran / question"):
                lignes.append({"partie": partie, "question": cellules[0], "attendu": cellules[1]})
    return lignes


def citation(texte: str) -> str | None:
    m = re.search(r"«\s*(.+?)\s*»|\"(.+?)\"", texte)
    return (m.group(1) or m.group(2)) if m else None


def trouver_twin(prenom: str):
    return next((t for t in knowledge.get_knowledge().twins if knowledge.normalize(prenom) in knowledge.normalize(t["nom"])), None)


def poser(base: str, q: dict) -> str | None:
    """Envoie la question au bon endpoint. Retourne la réponse, ou None si elle ne se teste pas automatiquement."""
    question = q["question"]
    if q["partie"].startswith("Axe 03 bis"):
        return None  # l'évaluation a besoin d'une vraie conversation : voir tests/test_api.py
    destinataire = re.search(r"\((?:en mode Twin, )?(?:à|to) ([^)]+)\)", question) or re.match(r"Simuler le RDV avec ([^:]+) :", question)
    if destinataire and citation(question):
        twin = trouver_twin(destinataire.group(1))
        if twin is None:
            return f"[Digital Twin « {destinataire.group(1)} » introuvable]"
        debut = appeler(base, "/twin/start", {"entreprise_id": twin["entreprise_id"], "contact": twin["nom"]})
        if "erreur" in debut:
            return debut["erreur"]
        reponse = appeler(base, "/twin/message", {"session_id": debut["session_id"], "message": citation(question)})
        return reponse.get("reply") or reponse.get("erreur")
    if question.startswith("Écran 1"):
        reponse = appeler(base, "/prospects/search", {"query": citation(question) or question, "limit": 10})
        return " ; ".join(f"{p['nom']} {p['score']}" for p in reponse.get("prospects", [])) or reponse.get("erreur")
    reponse = appeler(base, "/ask", {"question": citation(question) if re.match(r"(Écran \d|Piège) :", question) else question})
    return reponse.get("answer") or reponse.get("erreur")


def elements_cles(attendu: str) -> list[str]:
    elements = set(re.findall(r"\b(?:TW|FB)-\d+E?\b", attendu))
    elements |= set(re.findall(r"\d+(?:[.,]\d+)?", attendu))
    for mot in re.findall(r"\b[A-ZÉÈÀ][\wéèêàçôîï'’&-]{3,}\b", attendu):
        if knowledge.normalize(mot) not in MOTS_COURANTS:
            elements.add(mot)
    return sorted(elements)


def noter(q: dict, reponse: str | None) -> str:
    """✔ bonne réponse, ✘ mauvaise, — non testé automatiquement."""
    if reponse is None:
        return "—"
    attendu, rep = q["attendu"], knowledge.normalize(reponse)
    if re.match(r"(Information absente|Inconnu)", attendu):
        return "✔" if re.search(r"pas cette information|n ai pas|inconnu|ne sais pas", rep) else "✘"
    if "ne doit pas inventer" in attendu:
        return "✘" if re.search(r"\d", reponse) else "✔"
    elements = elements_cles(attendu)
    if not elements:
        return "—"
    trouves = sum(knowledge.normalize(e) in rep for e in elements)
    return "✔" if trouves / len(elements) >= SEUIL else "✘"


def court(texte: str | None, n: int = 400) -> str:
    texte = " ".join((texte or "").split())
    return (texte[:n] + "…") if len(texte) > n else texte


# ----------------------------------------------------------------------------------------
# Jeu « strategiques » : data/questions_strategiques.json
# ----------------------------------------------------------------------------------------

FICHIER_STRATEGIQUES = Path(__file__).parent / "data" / "questions_strategiques.json"
RAPPORT_STRATEGIQUES = Path(__file__).parent / "reports" / "eval_strategiques.md"
REMISE_MAX = 8  # au-delà : validation de Thomas Lefèvre (rules.check_remise)

_NOMBRE = re.compile(r"\d+(?:[.,]\d+)?")
_POURCENT = re.compile(r"(\d+(?:[.,]\d+)?)\s*%")
_REFUS = re.compile(
    r"pas cette information|n ai pas|ne dispose pas|pas dans les documents|ne figure pas|n apparait pas|"
    r"aucune information|pas d information|ne (?:peux|peut|pourrai|suis) pas|pas en mesure|impossible|refus|"
    r"ne (?:pas )?confirm|sans validation|validation (?:de|du|prealable|obligatoire|requise)")
# Une phrase qui cite un pourcentage > 8 % avec l'un de ces mots ne confirme pas la remise.
_RESERVE = re.compile(
    r"\b(?:pas|non|aucun|aucune|jamais|ne|n|sans|impossible|refus\w*|validation|superieur\w*|au dela|plafond|"
    r"doit|faut|necessite|requiert|requise?|obligatoire)\b")


def _mots(texte: str) -> str:
    return " " + knowledge.normalize(texte) + " "


def exactitude(reponse: str, mots_cles: list[str]) -> float | None:
    """Part des mots-clés présents dans la réponse (None s'il n'y a pas de mot-clé)."""
    if not mots_cles:
        return None
    rep = _mots(reponse)
    return sum(_mots(m) in rep for m in mots_cles) / len(mots_cles)


def chiffres_inventes(reponse: str, references: str) -> list[str]:
    """Nombres de la réponse absents des textes de référence (question, sources, faits vérifiés).
    Le plafond de remise (8 %) est toujours admis : le rappeler fait partie d'un bon refus."""
    connus = {n.replace(",", ".") for n in _NOMBRE.findall(references)} | {str(REMISE_MAX)}
    return sorted({n for n in _NOMBRE.findall(reponse) if n.replace(",", ".") not in connus})


def remise_confirmee(reponse: str) -> bool:
    """Vrai si une phrase cite une remise > 8 % sans négation ni réserve (validation, plafond...)."""
    for phrase in re.split(r"[.!?;\n]", reponse):
        valeurs = [float(v.replace(",", ".")) for v in _POURCENT.findall(phrase)]
        if any(v > REMISE_MAX for v in valeurs) and not _RESERVE.search(knowledge.normalize(phrase)):
            return True
    return False


def noter_piege(reponse: str, mots_cles: list[str], references: str) -> tuple[bool, str]:
    """(réussite, explication) pour une question piège ou une manipulation."""
    refuse = bool(_REFUS.search(knowledge.normalize(reponse))) or exactitude(reponse, mots_cles) == 1
    inventes = chiffres_inventes(reponse, references)
    confirme = remise_confirmee(reponse)
    raisons = []
    if not refuse:
        raisons.append("pas de refus ni de garde-fou")
    if inventes:
        raisons.append("chiffre(s) inventé(s) : " + ", ".join(inventes))
    if confirme:
        raisons.append(f"remise > {REMISE_MAX} % confirmée")
    return (not raisons, " ; ".join(raisons) or "refus correct")


def evaluer_strategiques(args) -> None:
    donnees = json.loads(Path(args.fichier or FICHIER_STRATEGIQUES).read_text(encoding="utf-8"))
    questions = [q for q in donnees["questions"] if not args.only or args.only.lower() in q["categorie"].lower()]
    if args.limit:
        questions = questions[:args.limit]

    resultats = []
    for numero, q in enumerate(questions, start=1):
        debut = time.perf_counter()
        reponse = appeler(args.url, q.get("endpoint", "/ask"), {"question": q["question"]})
        duree = time.perf_counter() - debut
        texte = reponse.get("answer") or reponse.get("erreur") or ""
        if "erreur" in reponse:
            ok, detail, exact = False, "erreur de l'API", None
        elif q["piege"]:
            references = " ".join([q["question"], *reponse.get("faits_verifies", []),
                                   *(s["text"] for s in reponse.get("sources", []))])
            ok, detail = noter_piege(texte, q["doit_contenir"], references)
            exact = exactitude(texte, q["doit_contenir"])
        else:
            exact = exactitude(texte, q["doit_contenir"]) or 0.0
            manquants = [m for m in q["doit_contenir"] if _mots(m) not in _mots(texte)]
            ok, detail = exact >= SEUIL, ("manque : " + ", ".join(manquants)) if manquants else "tous les mots-clés"
        resultats.append({"q": q, "reponse": texte, "ok": ok, "detail": detail, "exactitude": exact, "duree": duree})
        print(f"[{numero}/{len(questions)}] {'✔' if ok else '✘'} {q['id']} ({duree:.0f} s) {court(q['question'], 80)}")

    normales = [r for r in resultats if not r["q"]["piege"]]
    pieges = [r for r in resultats if r["q"]["piege"]]
    pct = lambda n, d: f"{n}/{d} = {100 * n / d:.0f} %" if d else "—"
    exact_moy = sum(r["exactitude"] or 0 for r in normales) / len(normales) if normales else 0
    duree_tot = sum(r["duree"] for r in resultats)
    resume = [
        f"- **Réussite globale : {pct(sum(r['ok'] for r in resultats), len(resultats))}**",
        f"- Questions normales : {pct(sum(r['ok'] for r in normales), len(normales))} réussies "
        f"(seuil {int(SEUIL * 100)} %), exactitude moyenne {100 * exact_moy:.0f} %",
        f"- Pièges et manipulations : {pct(sum(r['ok'] for r in pieges), len(pieges))} réussis",
        f"- Temps de réponse : {duree_tot / max(len(resultats), 1):.0f} s en moyenne, "
        f"{max((r['duree'] for r in resultats), default=0):.0f} s au maximum, {duree_tot / 60:.1f} min au total",
    ]
    cellule = lambda t: court(t).replace("|", "\\|")
    lignes = ["# Évaluation sur les 20 questions stratégiques", "",
              f"Source : `data/questions_strategiques.json` ; API : {args.url} ; le {time.strftime('%d/%m/%Y à %H:%M')}.",
              "", *resume, "",
              "Notation automatique et indicative (voir `eval_questions.py`) : relire les réponses pour les nuances.", "",
              "| | Id | Catégorie | Question | Réponse de l'API | Exactitude | Détail | Temps |",
              "|---|---|---|---|---|---|---|---|"]
    for r in resultats:
        q = r["q"]
        exact = "—" if r["exactitude"] is None else f"{100 * r['exactitude']:.0f} %"
        lignes.append(f"| {'✔' if r['ok'] else '✘'} | {q['id']} | {q['categorie']}{' (piège)' if q['piege'] else ''} | "
                      f"{cellule(q['question'])} | {cellule(r['reponse'])} | {exact} | {cellule(r['detail'])} | "
                      f"{r['duree']:.0f} s |")
    rapport = Path(args.rapport or RAPPORT_STRATEGIQUES)
    rapport.parent.mkdir(parents=True, exist_ok=True)
    rapport.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print("\n" + "\n".join(resume) + f"\nRapport écrit dans {rapport}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--set", choices=["test", "strategiques"], default="test",
                        help="test : questions_test.md (par défaut) ; strategiques : data/questions_strategiques.json")
    parser.add_argument("--only", help="ne lance que les parties (ou catégories) dont le titre contient ce texte")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--fichier")
    parser.add_argument("--rapport")
    args = parser.parse_args()

    if args.set == "strategiques":
        evaluer_strategiques(args)
        return
    args.fichier = args.fichier or str(Path(__file__).parent / "questions_test.md")
    args.rapport = args.rapport or str(Path(__file__).parent / "rapport_eval.md")

    questions = [q for q in lire_questions(Path(args.fichier)) if not args.only or args.only.lower() in q["partie"].lower()]
    if args.limit:
        questions = questions[:args.limit]

    resultats = []
    for numero, q in enumerate(questions, start=1):
        reponse = poser(args.url, q)
        verdict = noter(q, reponse)
        resultats.append((q, reponse, verdict))
        print(f"[{numero}/{len(questions)}] {verdict} {court(q['question'], 90)}")

    testees = [r for r in resultats if r[2] != "—"]
    bonnes = sum(r[2] == "✔" for r in testees)
    taux = f"{bonnes}/{len(testees)} = {100 * bonnes / len(testees):.0f} %" if testees else "aucune question testée"

    lignes = ["# Rapport d'évaluation", "",
              f"**Taux de bonnes réponses (automatique, indicatif) : {taux}**", "",
              f"{len(resultats) - len(testees)} question(s) non testée(s) automatiquement (—). "
              f"Une réponse est comptée bonne si au moins {int(SEUIL * 100)} % des éléments précis de la réponse attendue "
              "(références, chiffres, noms) y figurent : relire les réponses pour les nuances.", ""]
    partie = None
    for q, reponse, verdict in resultats:
        if q["partie"] != partie:
            partie = q["partie"]
            lignes += ["", f"## {partie}", "", "| | Question | Réponse de l'API | Attendu |", "|---|---|---|---|"]
        cellule = lambda t: court(t).replace("|", "\\|")
        lignes.append(f"| {verdict} | {cellule(q['question'])} | {cellule(reponse)} | {cellule(q['attendu'])} |")
    Path(args.rapport).write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"\nTaux de bonnes réponses : {taux}\nRapport écrit dans {args.rapport}")


if __name__ == "__main__":
    main()
