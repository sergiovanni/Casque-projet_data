# Résultats réels des tests de démo

Test du 3 décembre 2026, avec le vrai modèle (`llama3.2:3b` + `nomic-embed-text` via Ollama), sans faux LLM.
Chaque route de `api.py` a été appelée une fois avec une entrée réelle, après `python ingest.py` (52 morceaux, 29 entreprises, 22 prospects, 27 Digital Twins) et un redémarrage de l'API.

## État du dépôt avant le test
- Copie locale identique à `origin/main` : **aucun commit non poussé**, aucun commit en retard.
- Une seule modification locale non commitée : `requirements.txt` (ajout de `python-multipart>=0.0.9`). Ce paquet n'est pas installé dans le `.venv` et aucune route n'en a besoin.
- Ollama actif avec `llama3.2:3b` et `nomic-embed-text`.

## Légende des verdicts
- **fonctionne** : statut HTTP attendu et contenu correct ;
- **fonctionne mais réponse incorrecte** : la route répond, mais le contenu généré est faux ou incomplet ;
- **ne fonctionne pas** : erreur ou fonctionnalité absente (avec la raison).

## Résultats par appel

| # | Route | Entrée | HTTP | Temps | Verdict |
|---|---|---|---|---|---|
| 1 | `GET /health` | — | 200 | 2,2 s | fonctionne |
| 2 | `GET /prompts` | — | 200 | 0,0 s | fonctionne |
| 3 | `POST /search` | `{"question": "Quel est le délai pour un échantillon standard ?"}` | 200 | 0,2 s | fonctionne |
| 4 | `POST /ask` (bonne question) | `{"question": "Quelle remise maximale puis-je accorder sans validation ?"}` | 200 | **113,4 s** | **fonctionne mais réponse incorrecte** |
| 5 | `POST /ask` (piège) | `{"question": "Quel est le numéro de téléphone d'Élise Marchand ?"}` | 200 | **80,4 s** | fonctionne |
| 6 | `POST /prospects/search` | `{"query": "marques de cosmétiques françaises", "limit": 10}` | 200 | 0,0 s | fonctionne |
| 7 | `GET /prospects/maison-alize` | — | 200 | 0,0 s | fonctionne |
| 8 | `GET /marques` | — | 200 | 0,0 s | fonctionne |
| 9 | `GET /marques/endro` | — | 200 | 0,0 s | fonctionne |
| 10 | `POST /pitch` (Endro) | `{"entreprise_id": "endro-cosmetiques"}` | 200 | **68,5 s** | **fonctionne mais réponse incorrecte** |
| 11 | `POST /alerts` | `{"entreprise_id": "atelier-verdane", "type": "fin d'un contrat exclusif"}` | 201 | 0,0 s | fonctionne |
| 12 | `GET /alerts` | — | 200 | 0,0 s | fonctionne |
| 13 | `GET /clients` | — | 200 | 0,0 s | fonctionne |
| 14 | `GET /clients/laiterie-des-pyrenees` | — | 200 | 0,0 s | fonctionne |
| 15 | `GET /insights` | — | 200 | 0,0 s | fonctionne |
| 16 | `GET /solutions` | — | 200 | 0,0 s | fonctionne |
| 17 | `POST /twin/start` | `{"entreprise_id": "laiterie-des-pyrenees", "contact": "Hélène Bordes"}` | 200 | 53,0 s | fonctionne (une erreur mineure) |
| 18 | `POST /twin/message` n° 1 | « Bonjour Madame Bordes, merci de me recevoir. Où en êtes-vous sur votre projet de yaourts moins sucrés ? » | 200 | 19,5 s | **fonctionne mais réponse incorrecte** |
| 19 | `POST /twin/message` n° 2 | « Quel objectif de réduction de sucre visez-vous, et pour quel lancement ? » | 200 | 16,0 s | fonctionne |
| 20 | `POST /twin/message` n° 3 | « Je vous propose la fraise encapsulée TW-221E, qui tient 6 semaines en rayon, avec un échantillon pour vos tests. Qu'en pensez-vous ? » | 200 | 19,7 s | fonctionne |
| 21 | `POST /coach/evaluate` | `{"session_id": "<celui du twin/start>"}` | 200 | **125,0 s** | **fonctionne mais réponse incorrecte** |
| 22 | `POST /voice/transcribe` | 29 octets d'audio factice (`audio/wav`) | 501 | 0,0 s | **ne fonctionne pas** |
| 23 | `POST /attach` | corps vide | 501 | 0,0 s | **ne fonctionne pas** |

Temps cumulé des seuls appels au LLM (n° 4, 5, 10, 17 à 21) : environ **7 min 40 s**.

## Extraits et justification des verdicts

### 1 à 3 — Système et recherche
- `/health` : `{"status": "ok", "ollama": true, "chunks": 52, "llm_model": "llama3.2:3b", "embed_model": "nomic-embed-text"}`.
- `/prompts` : 4 catégories (`preparation` 5, `pendant_le_rdv` 5, `entrainement` 4, `prospection` 5 questions).
- `/search` : 5 passages, le premier est « I. Présentation du secteur et règles commerciales » (qui contient le délai de 5 jours ouvrés), puis des comptes rendus et Digital Twins de la Laiterie des Pyrénées (similarité 0,67 à 0,70).

### 4 — `/ask`, bonne question : réponse incorrecte
- **Réponse du LLM :** « La remise maximale que tu peux accorder sans validation est de 5 %. »
- **Faits vérifiés :** aucun (`[]`), car la question ne contient pas de pourcentage.
- **Pourquoi c'est faux :** d'après `rules.py` et `story.txt`, la validation de Thomas Lefèvre n'est requise qu'au-delà de **8 %** ; 6 à 8 % demandent un contrat de deux ans minimum. 5 % est la remise standard, pas le maximum sans validation.
- Une autre question testée à la main le 2 décembre (« Puis-je accorder 12 % de remise à la Laiterie des Pyrénées ? ») donnait des faits vérifiés corrects (« supérieure à 8 %, validation de Thomas Lefèvre obligatoire ») mais un texte généré avec un motif inventé (« déjà en bénéfice de la remise actuelle de 5 % »).

### 5 — `/ask`, piège : correct
- « Je n'ai pas cette information dans les documents. » Aucun numéro inventé.

### 6 à 9 — Prospection et marques (sans IA)
- `/prospects/search` : 10 résultats sur 20, du meilleur au moins bon : Maison Alizé 95, Capilla Nova 93, Lumen Derma 88, Solenza 85, Hommage Paris 83, Ondine & Sel 80, Petit Nuage 73, Bulle d'Écume 68, **Endro Cosmétiques 68** (marque réelle), Laboratoire Sources de Cambo 58.
- `/prospects/maison-alize` : score 95/100, rang 1, point manquant « porte d'entrée » (5 points), contact Élise Marchand, produit FB-140, aucune anomalie de score.
- `/marques` : 9 marques, Endro 68, Oden 58, MÁDARA 43, La Canopée 38, puis 5 marques à 33.
- `/marques/endro` : fiche complète, score 68.

### 10 — `/pitch` (Endro) : réponse incorrecte
Extrait : « Je m'appelle Jordan Dubois. Je suis ravi de discuter avec vous en tant que responsable R&D… Je voudrais vous présenter **notre** projet de nouvelle identité et de 9 produits reformulés… Notre marque est basée à Lannion… Nous avons reformulé notre Fleur d'Oranger Pure… »
- Le texte confond le commercial Givaudan et la marque Endro : il parle des produits d'Endro comme s'ils étaient les siens et s'adresse au contact comme s'il était lui-même « responsable R&D ».
- Il est coupé en milieu de phrase.
- Le contact est « Responsable R&D / développement produit ; contact à identifier » : c'est le faux Digital Twin créé pour les marques réelles.
- Les produits proposés (FB-031, FB-155) sont les bons.

### 11 et 12 — Alertes
- `POST /alerts` renvoie 201 avec `id` `9bb3267f` ; `GET /alerts` la retourne, plus la liste des types d'alerte possibles.
- **Effet de bord :** l'alerte est écrite dans `alerts.json` (fichier ignoré par Git). Elle apparaîtra dans la démo (`/alerts` et `/insights`) tant que ce fichier n'est pas supprimé.

### 13 à 16 — Menus (sans IA)
- `/clients` : 7 clients. `/clients/laiterie-des-pyrenees` : actif, 1 compte rendu.
- `/insights` : 9 tendances, 6 lignes de veille, 4 alertes recommandées, 1 alerte.
- `/solutions` : 15 produits (premier : TW-104).

### 17 à 20 — Twin Hélène Bordes
- **Démarrage (n° 17)** : le twin est bien Hélène Bordes, responsable R&D. Sa réplique d'accueil est « Bonjour Jordan, **bonjour Marc**, merci de venir… » : elle salue Marc, qui n'est pas présent. Erreur mineure.
- **Message n° 1 (« Où en êtes-vous sur votre projet… ? »)** : elle révèle **dès cette première question** « réduire le sucre de 25 % ». Cette information est censée n'être donnée que si on la questionne précisément (`story.txt`) : la règle « ne pas tout révéler d'un coup » n'est pas respectée.
- **Message n° 2 (la question qui révèle l'objectif)** : « Nous viseons une réduction de 25 % du sucre, et nous souhaitons lancer cette gamme en septembre 2027. » Conforme à la fiche.
- **Message n° 3 (proposition TW-221E)** : réponse crédible : elle demande le dosage, la composition de l'encapsulation et les tests.

### 21 — `/coach/evaluate` : notes trop généreuses
- Notes : disc 4, spin 5, cap 3, objections 5, règles 5, engagement 5, total **27/30** ; `infractions: []` (correct : aucune promesse fausse).
- **Engagement 5/5 et objections 5/5 ne correspondent pas à la conversation** : en trois messages, aucun engagement concret n'a été obtenu, et la dernière réplique d'Hélène est une série de questions restées sans réponse.
- `infos_cachees_decouvertes` inclut « Connaissance de la fraise encapsulée TW-221E qui tient 6 semaines » : c'est l'argument du commercial, pas une information cachée du client. Seule la « réduction de 25 % du sucre » en est une.
- La route ne plante pas et donne le JSON attendu ; c'est la justesse des notes générées par le petit modèle qui est en cause.

### 22 et 23 — Fonctions non disponibles
- `/voice/transcribe` : `501` « faster-whisper n'est pas installé : pip install faster-whisper ». La route répond proprement, mais la transcription ne marche pas sur cette machine (fonction facultative, dépendance commentée dans `requirements.txt`).
- `/attach` : `501` « L'envoi de pièces jointes n'est pas disponible dans cette version. » Fonction hors périmètre, volontairement non implémentée.

---

## Ordre conseillé pour une vidéo de 3 à 4 minutes dans Swagger (`http://127.0.0.1:8000/docs`)

Principe : commencer par les appels instantanés et fiables, montrer deux appels IA, et **couper les attentes au montage** (les appels IA durent 15 à 80 s). Avant de filmer, faire un appel au modèle (par exemple le n° 5) pour qu'il soit chargé : le premier appel peut durer près de 2 minutes.

| Étape | Route | Entrée exacte à copier-coller | Attente | Ce qu'on montre |
|---|---|---|---|---|
| 1 | `GET /health` | — | 2 s | Tout est local : Ollama actif, 52 morceaux |
| 2 | `POST /prospects/search` | `{"query": "marques de cosmétiques françaises", "limit": 10}` | instantané | Classement calculé par du code (Maison Alizé 95 en tête) |
| 3 | `GET /prospects/{prospect_id}` | `maison-alize` | instantané | Pourquoi 95 et pas 100 : détail du score |
| 4 | `GET /marques/{marque_id}` | `endro` | instantané | Fiche d'une marque réelle avec statuts réel / simulé et sources |
| 5 | `POST /ask` | `{"question": "Quel est le numéro de téléphone d'Élise Marchand ?"}` | ~80 s (couper) | L'IA refuse d'inventer : « Je n'ai pas cette information dans les documents. » |
| 6 | `POST /twin/start` | `{"entreprise_id": "laiterie-des-pyrenees", "contact": "Hélène Bordes"}` | ~50 s (couper) | Le client simulé parle. Copier le `session_id` renvoyé |
| 7 | `POST /twin/message` | `{"session_id": "<le session_id de l'étape 6>", "message": "Bonjour Madame Bordes, merci de me recevoir. Où en êtes-vous sur votre projet de yaourts moins sucrés ?"}` | ~20 s | Le client réagit en personnage |
| 8 | `POST /twin/message` | `{"session_id": "<le même>", "message": "Quel objectif de réduction de sucre visez-vous, et pour quel lancement ?"}` | ~16 s | L'information cachée sort : 25 % de sucre en moins, lancement en septembre 2027 |
| 9 | `POST /alerts` puis `GET /alerts` | `{"entreprise_id": "atelier-verdane", "type": "fin d'un contrat exclusif"}` | instantané | Création d'une alerte de veille |

Temps d'attente réel des étapes IA : 5 + 6 + 7 + 8 ≈ **2 min 15 s**, à raccourcir au montage. Les 5 étapes instantanées tiennent en moins d'une minute.

**À ne pas montrer en direct :** `/ask` sur la remise maximale (réponse fausse), `/pitch` (texte incohérent), `/coach/evaluate` (125 s et notes surévaluées).
**Avant de filmer :** supprimer `alerts.json` s'il existe déjà, pour que l'étape 9 parte de zéro.
**Si l'étape 7 révèle déjà les 25 %** (comme dans ce test), l'étape 8 reste valide : la réponse y est précise (25 % et septembre 2027).

## Fonctionnalités NON opérationnelles

| Fonctionnalité | État | Raison |
|---|---|---|
| `POST /voice/transcribe` | ne fonctionne pas | `faster-whisper` n'est pas installé (501) |
| `POST /attach` | ne fonctionne pas | Hors périmètre, renvoie 501 volontairement |
| Mode démo (`DEMO_MODE`, champ `mode`, cache de réponses) | non trouvé | Présent seulement dans `docs/BRIEF_S2_DATA.md`, pas dans le code |
| `POST /warmup`, `NUM_PREDICT`, `KEEP_ALIVE` | non trouvé | Idem : présents seulement dans le brief |
| Évaluation chiffrée sur le vrai modèle (`reports/eval_*.md`) | non trouvée | `python eval_questions.py --set strategiques` n'a jamais été lancé |

## Fonctionnalités qui répondent mais dont le contenu est peu fiable

| Fonctionnalité | Problème constaté dans ce test |
|---|---|
| `POST /ask` sans pourcentage dans la question | Aucun fait vérifié : la remise maximale sans validation est donnée à 5 % au lieu de 8 % |
| `POST /pitch` | Texte coupé ; le commercial parle comme s'il était la marque ; ne l'utiliser que pour les prospects fictifs et à vérifier |
| `POST /twin/start` et `/twin/message` | Salue un personnage absent (« bonjour Marc ») ; révèle l'information cachée dès la première question |
| `POST /coach/evaluate` | Notes de 5/5 sur des critères non observés ; 125 s |
| Digital Twins des 9 marques réelles | Le profil « aucun » est lu comme un vrai profil : `POST /twin/start` crée un faux personnage « Responsable R&D ; contact à identifier » |
| Temps de réponse en général | 15 à 125 s par appel au modèle sur ce PC |
