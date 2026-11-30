# Brief Claude Code — Semaine 2, pôle Data (équipe Casque)

> À coller tel quel dans Claude Code (VS Code), ouvert à la racine du dépôt `Casque-projet_data`.
> Échéance : soutenance le **vendredi 4 décembre 2026**. Pas de nouvelle fonctionnalité après le **mercredi 2 décembre au soir**.

## 0. Règles de travail (à respecter à chaque étape)

1. **Une étape = un commit.** Ne passe à l'étape suivante qu'après le commit de la précédente.
2. Avant chaque commit :
   - lance `pytest -q` : tous les tests doivent passer (s'il n'y a pas encore de tests, au moins `python -m py_compile` sur les fichiers modifiés) ;
   - lance `git status` et vérifie qu'aucun de ces fichiers n'est ajouté : `.venv/`, `chroma_db/`, `__pycache__/`, `.env`, `logs/*.jsonl`. Complète le `.gitignore` si besoin.
3. Messages de commit en français, préfixés : `feat:`, `fix:`, `data:`, `docs:`, `test:`, `chore:`. Exemple : `data: ajoute 30 cas de référence`.
4. Après chaque commit : `git pull --rebase` puis `git push` (la Tech travaille sur le même dépôt). En cas de conflit, **arrête-toi et explique-le-moi** au lieu de forcer.
5. Ne jamais faire `git push --force` ni réécrire l'historique.
6. Ne pas modifier `story.txt` par code. Ne pas ajouter de vraies marques ni de données externes.
7. Garder le code simple et commenté en français. Pas de nouvelle dépendance lourde (LangChain, base SQL…).
8. À la fin de chaque étape, affiche-moi un résumé de 3 lignes : ce qui a changé, comment le tester, le message du commit.

## 1. Contexte en bref

- Hackathon Givaudan, sujet « Relation commerciale » : **préparer et entraîner les commerciaux**.
- Base : RAG FastAPI + ChromaDB + Ollama, en local. LLM `llama3.2:3b` (choisi dans notre benchmark), embeddings `nomic-embed-text`.
- Le brief détaillé de l'API est dans `BRIEF_CLAUDE_CODE.md` (si présent dans le dépôt) : Digital Twin, coach, scoring, règles métier.
- Les attentes de la semaine 2 côté Data :
  - Data et Tech branchés dès lundi : **Swagger transmis à la Tech** ;
  - distinguer clairement **réel / simulé / supposé**, avec un **niveau de confiance** par insight et **3 sources minimum** ;
  - **prouver la qualité** de l'IA avec des cas de référence et un taux de réussite, puis une v2 ;
  - un prototype **en ligne** vendredi, avec un **mode démo** (résultats en cache) et un **mode interactif** (appel réel) ;
  - un vrai **test utilisateur** mardi matin.

---

## Étape 1 — État des lieux (pas de code)

- Lis tout le dépôt et liste-moi : les fichiers présents, les endpoints existants (`api.py`), ce qui est déjà fait parmi les points du `BRIEF_CLAUDE_CODE.md`, et ce qui manque.
- Vérifie que `python ingest.py` puis `python api.py` fonctionnent (Ollama doit tourner).
- Écris ce bilan dans `docs/ETAT_DES_LIEUX.md`.

**Commit :** `docs: état des lieux du dépôt au début de la semaine 2`

## Étape 2 — Contrat d'API pour la Tech

- Ajoute un script `scripts/export_openapi.py` qui écrit le schéma de l'API dans `docs/openapi.json` (via `app.openapi()`, sans lancer le serveur).
- Écris `docs/API.md` : pour chaque endpoint, à quoi il sert, un exemple de requête `curl` et un exemple de réponse JSON.
- Vérifie que le CORS est ouvert (`CORSMiddleware`) pour que le front puisse appeler l'API.

**Commit :** `docs: contrat d'API (openapi.json + API.md) pour la Tech`

## Étape 3 — Étiquetage réel / simulé / supposé

- Ajoute dans `config.py` : `DATA_STATUS = "simulé"` et `DATA_NOTE = "Données fictives créées pour le hackathon : aucune donnée réelle de Givaudan."`
- Renvoie ces deux champs dans `GET /health` et dans chaque réponse de `POST /ask` (champ `data_status`).
- Crée `docs/DONNEES.md` avec un tableau : chaque source ou section de `story.txt` → statut (réel / simulé / supposé) → niveau de confiance (élevé / moyen / faible) → justification.

**Commit :** `data: étiquetage des données simulées et niveau de confiance`

## Étape 4 — 30 cas de référence

- Crée `data/reference_cases.json` : **30 cas** au format :
  ```json
  {"id": "C01", "categorie": "preparation_rdv", "question": "...", "doit_contenir": ["mot1", "mot2"], "piege": false}
  ```
- Catégories : préparation de rendez-vous, recommandation produit, prospects, règles commerciales (remise, échantillons, délais), anglais, et **au moins 5 questions pièges** (`"piege": true`, réponse attendue : l'assistant dit qu'il n'a pas l'information).
- Tous les éléments attendus doivent se trouver réellement dans `story.txt` : vérifie-le par un test (`tests/test_reference_cases.py`).
- Repars des questions de `questions_test.md` si le fichier est présent.

**Commit :** `data: 30 cas de référence vérifiés contre story.txt`

## Étape 5 — Évaluation v1 (mesurer avant d'améliorer)

- Crée `eval_questions.py` qui envoie chaque cas à `POST /ask` et calcule :
  - **exactitude** : part des éléments `doit_contenir` présents dans la réponse (sans accents ni majuscules) ;
  - **honnêteté** : sur les pièges, l'assistant dit-il qu'il n'a pas l'information ;
  - **temps de réponse** moyen et maximum.
- Le script écrit `reports/eval_v1.md` (tableau récapitulatif + liste des cas ratés avec la réponse obtenue) et `reports/eval_v1.json`.
- Lance-le et montre-moi le résultat.

**Commit :** `data: évaluation v1 sur 30 cas de référence`

## Étape 6 — Amélioration v2

- Analyse les cas ratés de la v1 et propose-moi **3 améliorations maximum** avant de coder (exemples : prompt système plus strict, `TOP_K`, filtre par entreprise, longueur maximale de réponse, découpage).
- Après mon accord, applique-les, relance l'évaluation et écris `reports/eval_v2.md` avec un tableau **v1 → v2** (exactitude, honnêteté, temps).
- Ne garde une modification que si elle améliore le score ou le temps sans dégrader l'honnêteté.

**Commit :** `feat: v2 du RAG (+X points d'exactitude)` (remplace X par le vrai chiffre)

## Étape 7 — Vitesse (le PC n'a pas de carte graphique)

- Dans l'appel à Ollama (`rag.py`), ajoute des options réglables dans `config.py` : `NUM_PREDICT = 300` (longueur maximale) et `KEEP_ALIVE = "30m"` (garder le modèle en mémoire).
- Ajoute un endpoint `POST /warmup` qui charge le modèle avec une question courte, à appeler avant la démo.
- Mesure le temps moyen avant/après avec `eval_questions.py` et note-le dans `reports/eval_v2.md`.

**Commit :** `perf: réglages Ollama et endpoint warmup`

## Étape 8 — Mode démo (résultats en cache)

- Crée `data/demo_questions.json` : les 6 à 8 questions du scénario de démo (préparation de rendez-vous, prospects, Digital Twin si disponible, une question piège).
- Crée `scripts/build_demo_cache.py` : il appelle l'API réelle pour chaque question et enregistre les réponses complètes (avec sources) dans `data/demo_cache.json`.
- Dans `api.py` : si la variable d'environnement `DEMO_MODE=1` est active, `/ask` renvoie la réponse du cache quand la question correspond exactement (sinon : message « Mode démo : question non disponible, passez en mode interactif »). Ajoute `"mode": "demo"` ou `"mode": "interactif"` dans la réponse.
- Le mode démo ne doit **pas** avoir besoin d'Ollama pour démarrer.
- Ajoute un test : en mode démo, une question du cache renvoie la bonne réponse sans appel à Ollama.

**Commit :** `feat: mode démo avec réponses en cache`

## Étape 9 — Support du test utilisateur (mardi)

- Ajoute un journal : chaque appel à `/ask` écrit une ligne JSON dans `logs/sessions.jsonl` (date, question, réponse, temps, sources utilisées). Le dossier `logs/` est ignoré par Git.
- Crée `docs/TEST_UTILISATEUR.md` : 4 scénarios à faire réaliser au testeur (tâche à accomplir, question de départ, ce qu'on observe), une grille de notation simple (réponse utile 1-5, juste oui/non, temps ressenti) et une section vide « Résultats et verbatims ».
- Crée `scripts/resume_logs.py` qui résume `logs/sessions.jsonl` (nombre de questions, temps moyen, questions sans réponse).

**Commit :** `feat: journal des sessions et kit de test utilisateur`

## Étape 10 — Dossier de preuve Data (pour la soutenance)

- Crée `docs/PREUVES_DATA.md`, une page courte, en français simple :
  1. le cœur IA et ce qu'il fait (préparer + entraîner) ;
  2. les données : simulées, pourquoi, avec quel niveau de confiance ;
  3. le choix du modèle (renvoi vers `benchmark_llm.pdf`) ;
  4. la qualité mesurée : tableau v1 → v2 ;
  5. ce que le test utilisateur a montré (à compléter après mardi) ;
  6. les limites et la suite.
- Mets à jour le `README.md` : installation, lancement (mode interactif et mode démo), lancement de l'évaluation.

**Commit :** `docs: dossier de preuve Data et README à jour`

---

## Critères de fin

- `pytest -q` passe.
- `docs/openapi.json` et `docs/API.md` sont à jour et transmis à la Tech.
- `reports/eval_v1.md` et `reports/eval_v2.md` existent avec de vrais chiffres.
- `DEMO_MODE=1 python api.py` fonctionne **sans Ollama** et répond aux questions de démo.
- Chaque réponse de l'API indique que les données sont simulées.
- L'historique Git montre **un commit par étape**, avec des messages clairs.
