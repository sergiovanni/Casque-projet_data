# État des lieux du dépôt — début de la semaine 2

Date : 30 novembre 2026. Branche `main`, commit `e811dd4`.

## 1. Ce qui tourne (vérifié aujourd'hui)

| Vérification | Résultat |
|---|---|
| `pytest -q` (dans le `.venv`) | 51 tests passent |
| `python ingest.py` | OK en 52 s : 43 morceaux indexés ; 20 entreprises, 13 prospects, 15 produits, 18 Digital Twins |
| `python api.py` puis `GET /health` | `{"status": "ok", "ollama": true, "chunks": 43, "llm_model": "llama3.2:3b"}` |
| `POST /ask` « Quelle remise maximale puis-je accorder sans validation ? » | Réponse juste (8 %), en **1 min 45** (premier appel, modèle à charger) |
| `POST /ask` « Quel est le délai pour un échantillon standard ? » | Réponse juste (5 jours ouvrés), en **48 s** (modèle déjà chargé) |

**Point d'attention pour la démo et le test utilisateur :** une réponse de l'assistant prend environ 50 s sur ce PC
sans carte graphique, et près de 2 min au premier appel. Les étapes 7 (vitesse) et 8 (mode démo) du brief traitent ce point.

**Point d'attention pour la Tech :** avec `curl` dans Git Bash sous Windows, une question qui contient des accents
renvoie `{"detail": "There was an error parsing the body"}` (le texte n'est pas envoyé en UTF-8). Utiliser PowerShell,
Swagger (`/docs`) ou un fichier JSON (`curl --data-binary @question.json`). Le navigateur (`fetch`) n'a pas ce problème.

## 2. Fichiers présents

| Fichier | Rôle |
|---|---|
| `story.txt` | Seule source de données : clients, prospects, produits, Digital Twins, règles (689 lignes) |
| `config.py` | Réglages : modèles Ollama, Chroma, `TOP_K`, taille des morceaux, CORS (`CORS_ORIGINS`) |
| `knowledge.py` | Lecture structurée de `story.txt` : sections, entreprises, prospects, produits, règles, Digital Twins |
| `ingest.py` | Indexation dans ChromaDB, avec métadonnées `type` et `entreprise` |
| `rag.py` | Embeddings, recherche (filtrable par entreprise), appel au LLM |
| `scoring.py` | Score des prospects recalculé en Python, avec contrôle du total écrit |
| `rules.py` | Règles métier sans IA : remise, température, bio, quantité, détection d'infractions |
| `prompts.py` | Prompts Assistant, Pitch, Twin, Coach ; bibliothèque de questions |
| `api.py` | API FastAPI (17 routes documentées + la page `/`) |
| `index.html` | Interface web du prototype, servie sur `/` |
| `eval_questions.py` | Évaluation automatique sur `questions_test.md`, écrit `rapport_eval.md` |
| `questions_test.md` | Questions de test par axe, avec réponse attendue (dont des questions pièges) |
| `openapi.json`, `API.md` | Contrat d'API pour la Tech (racine du dépôt) |
| `tests/` | `test_api.py`, `test_cors.py`, `test_rules.py`, `test_scoring.py` |
| `clean.py`, `list.py` | Petits utilitaires (vider / lister la base vectorielle) |
| `benchmark_llm.pdf` | Benchmark qui justifie le choix de `llama3.2:3b` |
| `BRIEF_CLAUDE_CODE.md`, `docs/BRIEF_S2_DATA.md` | Briefs de la semaine 1 et de la semaine 2 |

Le front de l'équipe Tech (`Interface client/index.html`) est hors de ce dépôt.

## 3. Endpoints existants (`api.py`)

| Méthode et route | Rôle | IA ? |
|---|---|---|
| `GET /health` | État d'Ollama et nombre de morceaux indexés | Non |
| `GET /prompts` | Bibliothèque de questions par catégorie | Non |
| `POST /search` | Passages retrouvés, sans LLM (débogage) | Non |
| `POST /ask` | Assistant RAG, avec faits vérifiés par `rules.py` | Oui |
| `POST /voice/transcribe` | Audio → texte (`faster-whisper`, facultatif) | Non |
| `POST /attach` | Hors périmètre : renvoie 501 | — |
| `POST /prospects/search` | Prospects cosmétiques triés par score Python | Non |
| `GET /prospects/{id}` | Fiche prospect, « Pourquoi cette entreprise », détail du score | Non |
| `POST /pitch` | Pitch CAP adapté au profil DISC | Oui |
| `POST /alerts`, `GET /alerts` | Alertes de veille (fichier `alerts.json`) | Non |
| `GET /clients`, `GET /clients/{id}` | Liste et fiche client | Non |
| `GET /insights` | Tendances, veille, alertes | Non |
| `GET /solutions` | Catalogue produits | Non |
| `POST /twin/start`, `POST /twin/message` | Simulation de rendez-vous avec un Digital Twin | Oui |
| `POST /coach/evaluate` | Notation de la simulation (infractions détectées en Python) | Oui + règles |

## 4. Brief de la semaine 1 (`BRIEF_CLAUDE_CODE.md`) : ce qui est fait

| Point du brief | État |
|---|---|
| 4.1 `knowledge.py` (sections, entreprises, prospects, produits, règles) | Fait |
| 4.2 `ingest.py` avec métadonnées et recherche filtrée | Fait |
| 4.3 `scoring.py` (recalcul, alerte si total différent, tri) | Fait |
| 4.4 `rules.py` (5 fonctions, testées) | Fait |
| 4.5 Trois modes du LLM (Assistant, Twin, Coach) | Fait |
| 4.6 Tous les endpoints du tableau | Fait (voix : dépendance facultative non installée) |
| 4.7 Fichiers à livrer, tests, `eval_questions.py`, README | Fait |
| 5. Critères 1 à 4 (classement des prospects, fiche Maison Alizé, règles, infraction 12 %) | Couverts par les tests automatiques |
| 5. Critères 5 et 6 (information cachée du Twin, questions pièges) | Non revérifiés aujourd'hui avec le vrai LLM |
| CORS | Fait : localhost / 127.0.0.1 par défaut, `CORS_ORIGINS` pour le front déployé |

## 5. Brief de la semaine 2 : ce qui manque

| Étape | Ce qui existe déjà | Ce qui manque |
|---|---|---|
| 2. Contrat d'API | `openapi.json` à jour (identique à `app.openapi()`), `API.md` | Exemples `curl` et réponses JSON dans `API.md` ; script `scripts/export_openapi.py` |
| 3. Réel / simulé / supposé | — | `DATA_STATUS`, `DATA_NOTE`, champ `data_status` dans `/health` et `/ask`, `docs/DONNEES.md` |
| 4. 30 cas de référence | `questions_test.md` (59 lignes de tableau, dont des pièges) à reprendre | `data/reference_cases.json`, `tests/test_reference_cases.py` |
| 5. Évaluation v1 | `eval_questions.py` (sur `questions_test.md`, seuil 60 %) | Version sur les 30 cas : exactitude, honnêteté, temps ; `reports/eval_v1.md` et `.json` |
| 6. Amélioration v2 | — | Analyse des échecs, 3 améliorations, `reports/eval_v2.md` |
| 7. Vitesse | `max_tokens` déjà passé à Ollama (`num_predict`) au cas par cas | `NUM_PREDICT`, `KEEP_ALIVE` dans `config.py`, `POST /warmup` |
| 8. Mode démo | — | `data/demo_questions.json`, `scripts/build_demo_cache.py`, `DEMO_MODE=1`, champ `mode` |
| 9. Test utilisateur | — | Journal `logs/sessions.jsonl`, `docs/TEST_UTILISATEUR.md`, `scripts/resume_logs.py` |
| 10. Dossier de preuve | `README.md` complet pour la semaine 1 | `docs/PREUVES_DATA.md`, README (mode démo, évaluation) |

## 6. Remarques

- La réponse sur la remise maximale (8 %) est juste mais incomplète : `story.txt` précise que 6 à 8 % demandent un contrat
  de deux ans minimum. Les « faits vérifiés » ne se déclenchent que si la question contient un pourcentage. À regarder
  à l'étape 6.
- Les sessions du Digital Twin sont gardées en mémoire : elles sont perdues si l'API redémarre.
- Le `.gitignore` couvre `.venv/`, `chroma_db/`, `__pycache__/`, `.env`. Il manque `logs/` (ajouté à l'étape 9).
