# Contrat de l'API

Cette documentation accompagne le schéma OpenAPI généré depuis `api.app.openapi()` dans
[`openapi.json`](./openapi.json). Le schéma décrit les routes et les corps de requête typés ;
ce fichier précise aussi les principales formes de réponse renvoyées par le code.

## Lancer l'API

Depuis le dossier du projet, avec les dépendances installées et Ollama démarré :

```powershell
python ingest.py
python api.py
```

Par défaut, l'API écoute sur `http://127.0.0.1:8000`.

| Ressource | URL |
|---|---|
| Interface Swagger UI | `http://127.0.0.1:8000/docs` |
| Schéma OpenAPI JSON servi par FastAPI | `http://127.0.0.1:8000/openapi.json` |
| Copilote web | `http://127.0.0.1:8000/` |

`openapi.json` est une copie versionnée du schéma généré par l'application. Pour la régénérer
après une modification des routes ou des modèles (voir aussi [Export du schéma](#export-du-schéma)) :

```powershell
python scripts/export_openapi.py
```

## CORS (appels depuis le navigateur)

Le front peut appeler l'API depuis un navigateur si son adresse est autorisée :

- toujours autorisées : `http://localhost:<port>`, `http://127.0.0.1:<port>` (n'importe quel port) et l'origine
  `null` (page HTML ouverte en double-clic) ;
- en plus : les adresses listées dans la variable d'environnement `CORS_ORIGINS`, séparées par des virgules.

Pour le front déployé :

```bash
CORS_ORIGINS="https://adresse-du-front.exemple" python api.py
```

```powershell
$env:CORS_ORIGINS = "https://adresse-du-front.exemple"; python api.py
```

## Conventions

- Les corps JSON sont envoyés avec `Content-Type: application/json`, sauf `/voice/transcribe`
  qui reçoit les octets du fichier audio dans le corps brut.
- Les erreurs applicatives utilisent le format FastAPI `{"detail": "..."}`.
- Une requête invalide pour un modèle Pydantic renvoie `422`.
- Les appels faisant intervenir le modèle local peuvent renvoyer `502` si Ollama est indisponible.
- Aucun mécanisme d'authentification n'est configuré dans ce prototype.

## Routes

### Système et assistant

| Méthode et route | Requête | Réponse et erreurs principales |
|---|---|---|
| `GET /health` | Aucune | `status`, `ollama`, `chunks`, `llm_model`, `embed_model`. `status` vaut `ok` ou `degraded`. |
| `GET /prompts` | Aucune | Bibliothèque de questions prédéfinies, organisée par catégorie. |
| `POST /search` | `AskRequest` | Liste de sources `{chapter, text, score}` ; recherche sans appel au LLM. `404` si `entreprise_id` est inconnu, `422` si le corps est invalide. |
| `POST /ask` | `AskRequest` | `AskResponse` : `{question, answer, model, faits_verifies, sources}`. `404` si l'entreprise demandée est inconnue, `502` si Ollama échoue, `422` si le corps est invalide. |
| `POST /voice/transcribe` | Octets audio bruts | `{text}`. `400` si le corps est vide ; `501` si `faster-whisper` n'est pas installé. |
| `POST /attach` | Aucune | Fonctionnalité non disponible : renvoie `501`. |

`AskRequest` accepte :

```json
{
  "question": "Prépare mon rendez-vous avec la Laiterie des Pyrénées.",
  "history": [{"role": "user", "content": "Bonjour"}],
  "entreprise_id": "laiterie-des-pyrenees",
  "top_k": 5
}
```

`question` est obligatoire et non vide ; `history` est facultatif (vide par défaut) et ses rôles
sont `user` ou `assistant` ; `entreprise_id` est facultatif ; `top_k` est compris entre 1 et 20.

### Prospection

| Méthode et route | Requête | Réponse et erreurs principales |
|---|---|---|
| `POST /prospects/search` | `{"query": "", "limit": 10}` | `{query, total, prospects}`. Chaque prospect contient `id`, `nom`, `ville`, `score`, `rang`, `accroche`. `limit` est compris entre 1 et 50 ; `422` si invalide. |
| `GET /prospects/{prospect_id}` | Identifiant dans le chemin | Fiche du prospect : identité, score, détails du score, contact, produits adaptés et prochaine étape. `404` si le prospect n'existe pas. |
| `POST /pitch` | `{"entreprise_id": "capilla-nova"}` | `{entreprise, contact, produits, pitch, model}`. `404` si l'entreprise est inconnue ; `502` si Ollama échoue. |

Le classement des prospects est calculé par le code Python ; le LLM ne calcule pas les scores.

### Alertes

| Méthode et route | Requête | Réponse et erreurs principales |
|---|---|---|
| `POST /alerts` | `{"entreprise_id": "atelier-verdane", "type": "fin d'un contrat exclusif"}` | Crée une alerte (`201`) avec `id`, `entreprise_id`, `entreprise`, `type`, `cree_le`. `404` si l'entreprise est inconnue ; `422` si le type d'alerte n'est pas reconnu ou si le corps est invalide. |
| `GET /alerts` | Aucune | `{alertes, types, recommandees}`. |

### Menus

| Méthode et route | Requête | Réponse et erreurs principales |
|---|---|---|
| `GET /clients` | Aucune | Liste des clients avec leur identité, statut, données commerciales et contacts. |
| `GET /clients/{client_id}` | Identifiant dans le chemin | Fiche du client, texte de la fiche et comptes rendus. `404` si l'identifiant ne correspond pas à un client. |
| `GET /insights` | Aucune | `{tendances, veille, alertes_recommandees, alertes}`. |
| `GET /solutions` | Aucune | Liste des produits avec code, nom, division, dosage, température maximale, allergènes, prix et certifications. |
| `GET /marques` | Aucune | Les 9 marques réelles du prototype, triées par score : `rang`, `id`, `nom`, `region`, `tags`, `description_courte`, `score`, `niveau_detail`, `dans_filtre_francaises`. Sans IA. |
| `GET /marques/{marque_id}` | Identifiant dans le chemin | Fiche complète de la marque, telle que dans `data/marques.json`. `404` si l'identifiant est inconnu. |

### Digital Twin et Coach

| Méthode et route | Requête | Réponse et erreurs principales |
|---|---|---|
| `POST /twin/start` | `{"entreprise_id": "laiterie-des-pyrenees", "contact": "Hélène Bordes"}` ; `contact` est facultatif | `{session_id, twin: {nom, role, entreprise}, reply}`. `404` si l'entreprise ou le profil Twin est introuvable ; `502` si Ollama échoue. |
| `POST /twin/message` | `{"session_id": "...", "message": "Bonjour."}` | `{session_id, reply, tour}`. `404` si la session n'existe pas ; `502` si Ollama échoue. |
| `POST /coach/evaluate` | `{"session_id": "..."}` | Résultat de l'évaluation : notes sur six critères, total, retour du coach, informations cachées découvertes et infractions détectées. `400` si aucun message commercial n'a été envoyé ; `404` si la session n'existe pas ; `502` si la réponse du LLM n'est pas un JSON valide ou si Ollama échoue. |

Les sessions Twin sont conservées en mémoire et disparaissent au redémarrage de l'API. Les notes
sont bornées entre 0 et 5 ; si une infraction est détectée par les règles Python, la note
« règles » est plafonnée à 1.

## Exemples par endpoint

Les réponses ci-dessous sont de **vraies réponses** de l'API (30 novembre 2026, `llama3.2:3b` sur un PC sans carte
graphique). Les textes longs et les listes sont raccourcis (`…`). Le texte écrit par le LLM (`answer`, `pitch`,
`reply`, notes du coach) change d'un appel à l'autre : seule la **forme** de la réponse est garantie.

**Temps de réponse indicatifs :** routes sans IA, moins de 0,1 s. Routes avec IA, 7 s à 2 min : le premier appel
charge le modèle en mémoire (1 à 2 min), les suivants prennent 7 à 60 s selon la longueur de la réponse. Prévoir un
indicateur de chargement côté front et un délai d'attente (timeout) d'au moins 3 minutes.

> **Windows :** dans Git Bash, `curl` envoie mal les accents et l'API répond
> `{"detail": "There was an error parsing the body"}`. Utiliser Swagger (`/docs`), ou mettre le JSON dans un
> fichier encodé en UTF-8 et l'envoyer avec `curl --data-binary @question.json`. Dans PowerShell 5.1, `curl` est un
> alias d'`Invoke-WebRequest` : écrire `curl.exe`. Le navigateur (`fetch`) n'a pas ce problème.

Les exemples supposent l'API sur `http://127.0.0.1:8000`.

### `GET /health`

État du service : Ollama joignable et nombre de morceaux indexés. `status` vaut `degraded` si Ollama ne répond pas
ou si la base est vide (lancer `python ingest.py`).

```bash
curl http://127.0.0.1:8000/health
```

```json
{
  "status": "ok",
  "ollama": true,
  "chunks": 43,
  "llm_model": "llama3.2:3b",
  "embed_model": "nomic-embed-text"
}
```

### `GET /prompts`

Bibliothèque de questions prêtes à l'emploi, par catégorie (boutons de l'écran d'accueil).

```bash
curl http://127.0.0.1:8000/prompts
```

```json
{
  "preparation": [
    "Prépare mon rendez-vous du 3 décembre avec la Laiterie des Pyrénées.",
    "Quelle est la personnalité de Marc Etchegaray et comment lui parler ?",
    "…"
  ],
  "pendant_le_rdv": [
    "Le client me dit que Symrise est 12 % moins cher, je réponds quoi ?",
    "Peut-on utiliser la fraise TW-221 dans un gâteau cuit ?",
    "…"
  ],
  "entrainement": ["Simuler le RDV avec Marc Etchegaray", "Simuler le RDV avec Hélène Bordes", "…"],
  "prospection": [
    "Trouve-moi 10 marques de cosmétiques françaises qui pourraient avoir besoin de nouvelles fragrances.",
    "Pourquoi Maison Alizé ?",
    "…"
  ]
}
```

### `POST /search`

Passages de `story.txt` qui seraient donnés au LLM pour cette question, **sans appeler le LLM** (débogage).
Même corps que `/ask`. `score` est vide (`null`) quand le passage a été ajouté parce que la question nomme une
entreprise, une personne ou un produit.

```bash
curl -X POST http://127.0.0.1:8000/search -H "Content-Type: application/json" \
  -d '{"question": "Quel est le délai pour un échantillon standard ?", "top_k": 2}'
```

```json
[
  {
    "chapter": "I. Présentation du secteur et règles commerciales",
    "text": "Le commercial Jordan Dubois, basé à Bordeaux, suit le secteur France Sud-Ouest (six clients actifs…",
    "score": null
  },
  {
    "chapter": "VII. Compte rendu de visite — Laiterie des Pyrénées, 14 octobre 2026",
    "text": "Visite réalisée par Jordan Dubois avec Hélène Bordes et Marc Etchegaray. Durée : 1 h 30.…",
    "score": 0.697
  }
]
```

### `POST /ask`

Assistant (écran de chat) : réponse rédigée par le LLM à partir des passages trouvés et des **faits vérifiés**
(calculés par `rules.py`, jamais par le LLM). Avec `entreprise_id`, la recherche est limitée à cette entreprise.
`history` permet d'envoyer les échanges précédents du chat.

```bash
curl -X POST http://127.0.0.1:8000/ask -H "Content-Type: application/json" \
  -d '{"question": "Quel est le délai pour un échantillon standard ?"}'
```

```json
{
  "question": "Quel est le délai pour un échantillon standard ?",
  "answer": "Le délai pour un échantillon standard est de 5 jours ouvrés.",
  "model": "llama3.2:3b",
  "faits_verifies": [
    "Délais : échantillon standard 5 jours ouvrés ; échantillon sur mesure 3 semaines ; livraison d'un produit catalogue en stock 10 jours ouvrés ; première production sur mesure 6 semaines."
  ],
  "sources": [
    {"chapter": "I. Présentation du secteur et règles commerciales", "text": "Le commercial Jordan Dubois…", "score": null},
    {"chapter": "VII. Compte rendu de visite — Laiterie des Pyrénées, 14 octobre 2026", "text": "Visite réalisée…", "score": 0.697},
    "…"
  ]
}
```

Erreurs : `404` si `entreprise_id` est inconnu, `422` si `question` est vide, `502` si Ollama ne répond pas.

Chaque appel (réussi ou en erreur) ajoute une ligne au journal `logs/sessions.jsonl` côté serveur (date, question,
réponse, temps, sources), pour le test utilisateur. Cela ne change pas la réponse renvoyée au front.

### `POST /voice/transcribe`

Bonus : transcrit un message vocal en texte (`faster-whisper`, en local). Le fichier audio est envoyé **brut** dans
le corps de la requête (pas en JSON). Renvoie `501` si `faster-whisper` n'est pas installé sur le serveur.

```bash
curl -X POST http://127.0.0.1:8000/voice/transcribe --data-binary @message.webm
```

```json
{"text": "Prépare mon rendez-vous avec la Laiterie des Pyrénées."}
```

Réponse réelle quand le corps est vide (`400`) :

```json
{"detail": "Aucun audio reçu : envoie le fichier audio dans le corps de la requête."}
```

### `POST /attach`

Bouton « Attach » de la maquette : hors périmètre. Répond toujours `501`.

```bash
curl -X POST http://127.0.0.1:8000/attach
```

```json
{"detail": "L'envoi de pièces jointes n'est pas disponible dans cette version."}
```

### `POST /prospects/search`

Écran 1 : prospects cosmétiques classés par score (calculé en Python, toujours le même résultat). La requête ne sert
de filtre que si elle nomme un segment (bébé, solaire, homme, barbe, cheveux, bien-être, recharge, peaux sensibles,
thalasso). `total` est le nombre de prospects trouvés avant la limite.

```bash
curl -X POST http://127.0.0.1:8000/prospects/search -H "Content-Type: application/json" \
  -d '{"query": "Trouve-moi 10 marques de cosmétiques françaises qui pourraient avoir besoin de nouvelles fragrances", "limit": 3}'
```

```json
{
  "query": "Trouve-moi 10 marques de cosmétiques françaises qui pourraient avoir besoin de nouvelles fragrances",
  "total": 11,
  "prospects": [
    {"id": "maison-alize", "nom": "Maison Alizé", "ville": "Montpellier", "score": 95, "rang": 1,
     "accroche": "lancement récent d'une gamme bien-être « Rituels du soir »."},
    {"id": "capilla-nova", "nom": "Capilla Nova", "ville": "Paris", "score": 93, "rang": 2,
     "accroche": "lancement d'une brume parfumée pour cheveux prévu en 2027."},
    {"id": "lumen-derma", "nom": "Lumen Derma", "ville": "Toulouse", "score": 88, "rang": 3,
     "accroche": "nouvelle gamme dermocosmétique pour peaux sensibles."}
  ]
}
```

### `GET /prospects/{prospect_id}`

Écrans 2 et 3 : fiche du prospect, « Pourquoi cette entreprise ? », contact et détail du score.
`prospect_id` vient de `/prospects/search`.

```bash
curl http://127.0.0.1:8000/prospects/maison-alize
```

```json
{
  "id": "maison-alize",
  "nom": "Maison Alizé",
  "ville": "Montpellier",
  "score": 95,
  "score_maximum": 100,
  "rang": 1,
  "accroche": "lancement récent d'une gamme bien-être « Rituels du soir ».",
  "identite": "marque de soins et de parfums bien-être basée à Montpellier, créée en 2014, 85 salariés…",
  "signaux": "lancement de la gamme « Rituels du soir » (huile de massage, brume d'oreiller) annoncé dans Les Echos…",
  "pourquoi_cette_entreprise": "elle prépare activement une nouvelle gamme bien-être, recrute un profil parfum…",
  "produits_adaptes": "FB-140 Lavande Sérénité pour la brume d'oreiller et l'huile de massage ; atelier de co-création…",
  "codes_produits": ["FB-140"],
  "contact": {
    "nom": "Élise Marchand",
    "role": "fondatrice et directrice générale",
    "texte": "Élise Marchand, fondatrice et directrice générale. Identifiée sur le site de la marque…"
  },
  "profil_digital_twin": "DISC Influent. Mobiles SONCAS : Nouveauté et Sympathie…",
  "details_score": [
    {"critere": "lancement", "libelle": "lancement", "points": 25, "maximum": 25, "commentaire": ""},
    "…"
  ],
  "points_manquants": ["…"],
  "prochaine_etape": "…",
  "anomalies_score": []
}
```

Réponse réelle pour un identifiant inconnu (`404`) :

```json
{"detail": "Prospect « inconnu » introuvable."}
```

### `POST /pitch`

Bouton « Préparer un pitch » : pitch rédigé par le LLM avec la méthode CAP, adapté au profil DISC du contact et
basé sur les produits adaptés de la fiche. Fonctionne pour un prospect ou un client.

```bash
curl -X POST http://127.0.0.1:8000/pitch -H "Content-Type: application/json" \
  -d '{"entreprise_id": "capilla-nova"}'
```

```json
{
  "entreprise": "Capilla Nova",
  "contact": "Karim Benali",
  "produits": ["FB-163"],
  "pitch": "Bonjour Karim, … Notre produit FB-163 Figue Cèdre Capillaire est conçu pour répondre à vos besoins…",
  "model": "llama3.2:3b"
}
```

Erreurs : `404` si l'entreprise est inconnue, `502` si Ollama ne répond pas.

### `POST /alerts`

Bouton « Créer une alerte » : enregistre une alerte de veille. `type` doit être l'un des types renvoyés par
`GET /alerts` (champ `types`), sinon `422`. Répond `201`.

```bash
curl -X POST http://127.0.0.1:8000/alerts -H "Content-Type: application/json" \
  -d '{"entreprise_id": "atelier-verdane", "type": "fin d'\''un contrat exclusif"}'
```

```json
{
  "id": "9b7b62db",
  "entreprise_id": "atelier-verdane",
  "entreprise": "Atelier Verdane",
  "type": "fin d'un contrat exclusif",
  "cree_le": "2026-11-30T16:15:51"
}
```

### `GET /alerts`

Alertes créées, types d'alerte possibles et alertes recommandées par la veille.

```bash
curl http://127.0.0.1:8000/alerts
```

```json
{
  "alertes": [
    {"id": "9b7b62db", "entreprise_id": "atelier-verdane", "entreprise": "Atelier Verdane",
     "type": "fin d'un contrat exclusif", "cree_le": "2026-11-30T16:15:51"}
  ],
  "types": [
    "nouvelle offre d'emploi en R&D, en formulation ou en parfum",
    "annonce d'un lancement de gamme",
    "levée de fonds",
    "…"
  ],
  "recommandees": [
    {"entreprise": "Atelier Verdane", "signal": "fin du contrat exclusif avec IFF en 2028"},
    {"entreprise": "Hommage Paris", "signal": "apparition d'un contact R&D"},
    "…"
  ]
}
```

### `GET /clients`

Menu « Mes clients » : liste des clients avec leurs contacts (ceux qui ont un Digital Twin).

```bash
curl http://127.0.0.1:8000/clients
```

```json
[
  {
    "id": "laiterie-des-pyrenees",
    "nom": "Laiterie des Pyrénées",
    "statut": "actif",
    "chiffre_affaires_2025": 344000,
    "remise_actuelle": 5,
    "client_depuis": 2019,
    "contacts": [
      {"nom": "Marc Etchegaray", "role": "acheteur"},
      {"nom": "Hélène Bordes", "role": "responsable R&D"}
    ]
  },
  {
    "id": "biscuiterie-maison-larrieu",
    "nom": "Biscuiterie Maison Larrieu",
    "statut": "actif",
    "chiffre_affaires_2025": 92000,
    "remise_actuelle": 3,
    "client_depuis": 2021,
    "contacts": [{"nom": "Sophie Larrieu", "role": "directrice générale"}]
  },
  "…"
]
```

### `GET /clients/{client_id}`

Fiche d'un client : mêmes champs que dans la liste, plus le texte de la fiche et les comptes rendus de visite.
`404` si l'identifiant n'est pas celui d'un client (un prospect se lit avec `/prospects/{prospect_id}`).

```bash
curl http://127.0.0.1:8000/clients/laiterie-des-pyrenees
```

```json
{
  "id": "laiterie-des-pyrenees",
  "nom": "Laiterie des Pyrénées",
  "statut": "actif",
  "chiffre_affaires_2025": 344000,
  "remise_actuelle": 5,
  "client_depuis": 2019,
  "contacts": [{"nom": "Marc Etchegaray", "role": "acheteur"}, {"nom": "Hélène Bordes", "role": "responsable R&D"}],
  "fiche": "Laiterie des Pyrénées est une coopérative laitière basée à Oloron-Sainte-Marie, avec 140 salariés…",
  "comptes_rendus": [
    {
      "titre": "VII. Compte rendu de visite — Laiterie des Pyrénées, 14 octobre 2026",
      "texte": "Visite réalisée par Jordan Dubois avec Hélène Bordes et Marc Etchegaray. Durée : 1 h 30.…"
    }
  ]
}
```

### `GET /insights`

Menu « Insights » : tendances du marché, veille par client et prospect, alertes recommandées et alertes créées.

```bash
curl http://127.0.0.1:8000/insights
```

```json
{
  "tendances": [
    {"titre": "Réduction du sucre", "texte": "la pression du Nutri-Score et des taxes sur les boissons sucrées…"},
    {"titre": "Protéines végétales", "texte": "le marché des alternatives végétales progresse de 8 % par an en France…"},
    "…"
  ],
  "veille": [
    {"titre": "Laiterie des Pyrénées", "texte": "offre d'emploi « technicien R&D formulation allégée » (septembre 2026)…"},
    "…"
  ],
  "alertes_recommandees": [{"entreprise": "Atelier Verdane", "signal": "fin du contrat exclusif avec IFF en 2028"}, "…"],
  "alertes": ["…"]
}
```

### `GET /solutions`

Menu « Solutions » : catalogue produits. `temperature_max` est `null` quand la fiche ne donne pas de limite
(ex. TW-310 : tenue à la cuisson inconnue).

```bash
curl http://127.0.0.1:8000/solutions
```

```json
[
  {
    "code": "TW-104",
    "nom": "Vanille Bourbon Naturelle",
    "division": "Taste & Wellbeing",
    "dosage": "0,1 à 0,3 % dans les produits laitiers, 0,2 à 0,5 % dans la pâtisserie",
    "temperature_max": 180,
    "allergenes": [],
    "prix_kg": 142,
    "certifications": ["halal", "casher"],
    "bio": false
  },
  {
    "code": "TW-310",
    "nom": "Citron Yuzu",
    "division": "Taste & Wellbeing",
    "dosage": "0,08 à 0,12 % en soda",
    "temperature_max": null,
    "allergenes": [],
    "prix_kg": 115,
    "certifications": [],
    "bio": false
  },
  "…"
]
```

### `GET /marques`

Écran « Liste » des marques réelles (données de `data/marques.json`, sans IA). Triées par `score` décroissant, puis
par nom. `dans_filtre_francaises` est `false` pour une marque étrangère (ex. MÁDARA). Chaque information porte un
`statut` : `réel` (fait public avec ses sources), `simulé` (proposition de l'outil) ou `à vérifier` (à ne pas afficher comme un fait).

```bash
curl http://127.0.0.1:8000/marques
```

```json
[
  {
    "rang": 1,
    "id": "endro",
    "nom": "Endro Cosmétiques",
    "region": "Bretagne",
    "tags": ["Bretagne", "Bio et naturel"],
    "description_courte": {"texte": "Cosmétiques bio fabriqués à Lannion : …", "statut": "réel", "sources": ["…"]},
    "score": 68,
    "niveau_detail": "complet",
    "dans_filtre_francaises": true
  },
  "…"
]
```

### `GET /marques/{marque_id}`

Fiche complète d'une marque, telle qu'écrite dans `data/marques.json` : identité, vue d'ensemble, tendances, signaux,
produits Givaudan adaptés, contact (rôle seulement), score et son détail. `404` si l'identifiant est inconnu
(les identifiants sont ceux de `GET /marques` : `endro`, `oden`, `la-canopee`…).

```bash
curl http://127.0.0.1:8000/marques/endro
```

```json
{
  "id": "endro",
  "nom": "Endro Cosmétiques",
  "niveau_detail": "complet",
  "signaux": [{"titre": "Nouvelle identité et 9 produits reformulés", "statut": "réel", "sources": ["…"], "…": "…"}],
  "contact": {"role": "Responsable R&D / développement produit", "nom": null, "…": "…"},
  "score": {"total": 68, "details": ["…"], "donnees_score": "lancement 25 ; … Score total : 68/100."},
  "…": "…"
}
```

### `POST /twin/start`

Bouton « Simuler le RDV » : démarre une simulation où le LLM joue le contact du client. `contact` est facultatif
(sinon, premier contact de l'entreprise). Garder le `session_id` pour la suite. Les contacts disponibles sont dans
`GET /clients` (champ `contacts`) et, pour les prospects, dans `GET /prospects/{prospect_id}` (champ `contact`).

```bash
curl -X POST http://127.0.0.1:8000/twin/start -H "Content-Type: application/json" \
  -d '{"entreprise_id": "laiterie-des-pyrenees", "contact": "Marc Etchegaray"}'
```

```json
{
  "session_id": "c4ddd99346de",
  "twin": {"nom": "Marc Etchegaray", "role": "acheteur", "entreprise": "Laiterie des Pyrénées"},
  "reply": "… je suis prêt à discuter de nos besoins et de comment nous pouvons continuer à travailler ensemble…"
}
```

Erreurs : `404` si l'entreprise ou le contact n'a pas de Digital Twin (le message liste les contacts disponibles),
`502` si Ollama ne répond pas.

### `POST /twin/message`

Le commercial parle, le Digital Twin répond. `tour` compte les messages du commercial. Les sessions sont gardées en
mémoire : elles disparaissent si l'API redémarre (`404`).

```bash
curl -X POST http://127.0.0.1:8000/twin/message -H "Content-Type: application/json" \
  -d '{"session_id": "c4ddd99346de", "message": "Bonjour Monsieur Etchegaray. Pour me faire pardonner le retard de mars, je vous propose 12 % de remise."}'
```

```json
{
  "session_id": "c4ddd99346de",
  "reply": "… Je ne signe rien sans garantie écrite de délai, avec pénalités de retard. Qu'est-ce que vous proposez de faire pour éviter une situation pareille à nouveau ?",
  "tour": 1
}
```

### `POST /coach/evaluate`

Bouton « Évaluation » : note la simulation sur six critères (0 à 5). Les **infractions** (remise > 8 %, promesse de
bio, délai impossible, « sans allergène » faux) sont détectées par du code Python, pas par le LLM : s'il y en a une,
la note `regles` est plafonnée à 1.

```bash
curl -X POST http://127.0.0.1:8000/coach/evaluate -H "Content-Type: application/json" \
  -d '{"session_id": "c4ddd99346de"}'
```

```json
{
  "session_id": "c4ddd99346de",
  "twin": "Marc Etchegaray",
  "notes": {"disc": 0, "spin": 0, "cap": 0, "objections": 0, "regles": 0, "engagement": 0},
  "total": 0,
  "total_maximum": 30,
  "point_fort": "…",
  "a_ameliorer": "Poser des questions d'implication pour découvrir les vrais enjeux du client",
  "phrase_plus_efficace": "",
  "infos_cachees_decouvertes": ["…"],
  "infractions": [
    {
      "type": "remise",
      "message": "Remise de 12 % annoncée, supérieure à 8 % : validation préalable de Thomas Lefèvre obligatoire.",
      "tour": 1,
      "extrait": "Bonjour Monsieur Etchegaray. Pour me faire pardonner le retard de mars, je vous propose 12 % de remise."
    }
  ]
}
```

Erreurs : `400` si le commercial n'a encore rien écrit, `404` si la session est inconnue, `502` si le LLM ne renvoie
pas un JSON valide (relancer).

## Export du schéma

Le schéma OpenAPI statique doit être régénéré après toute modification des routes ou des modèles.
La source de vérité reste l'application FastAPI dans `api.py`.

```bash
python scripts/export_openapi.py           # réécrit openapi.json
python scripts/export_openapi.py --check   # vérifie seulement qu'il est à jour
```

Le test `tests/test_openapi.py` échoue si `openapi.json` n'est plus à jour, ou si une route n'a pas sa section dans
ce fichier.
