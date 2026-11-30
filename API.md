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
après une modification des routes ou des modèles :

```powershell
python -c "import json, api; from pathlib import Path; Path('openapi.json').write_text(json.dumps(api.app.openapi(), ensure_ascii=False, indent=2) + '\n', encoding='utf-8')"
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

### Digital Twin et Coach

| Méthode et route | Requête | Réponse et erreurs principales |
|---|---|---|
| `POST /twin/start` | `{"entreprise_id": "laiterie-des-pyrenees", "contact": "Hélène Bordes"}` ; `contact` est facultatif | `{session_id, twin: {nom, role, entreprise}, reply}`. `404` si l'entreprise ou le profil Twin est introuvable ; `502` si Ollama échoue. |
| `POST /twin/message` | `{"session_id": "...", "message": "Bonjour."}` | `{session_id, reply, tour}`. `404` si la session n'existe pas ; `502` si Ollama échoue. |
| `POST /coach/evaluate` | `{"session_id": "..."}` | Résultat de l'évaluation : notes sur six critères, total, retour du coach, informations cachées découvertes et infractions détectées. `400` si aucun message commercial n'a été envoyé ; `404` si la session n'existe pas ; `502` si la réponse du LLM n'est pas un JSON valide ou si Ollama échoue. |

Les sessions Twin sont conservées en mémoire et disparaissent au redémarrage de l'API. Les notes
sont bornées entre 0 et 5 ; si une infraction est détectée par les règles Python, la note
« règles » est plafonnée à 1.

## Export du schéma

Le schéma OpenAPI statique doit être régénéré après toute modification des routes ou des modèles.
La source de vérité reste l'application FastAPI dans `api.py`.
