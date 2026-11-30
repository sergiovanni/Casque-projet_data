# Test utilisateur — AI Sales Copilot (équipe Casque)

Date : mardi 1er décembre 2026, matin. Durée conseillée : 30 à 40 minutes par testeur.

Le testeur joue **Jordan Dubois**, commercial Givaudan du secteur France Sud-Ouest. Toutes les données sont
**fictives** (créées pour le hackathon). On teste l'outil, pas le testeur : s'il bloque, c'est une information utile.

## Avant l'arrivée du testeur (15 min avant)

1. Ollama tourne : `ollama list` affiche `llama3.2:3b` et `nomic-embed-text`.
2. Lancer l'API : `python api.py`, puis ouvrir `http://127.0.0.1:8000/health` → `"status": "ok"`.
3. **Chauffer le modèle** : poser une question dans l'interface (par exemple « Quel est le délai pour un échantillon
   standard ? »). Le premier appel prend 1 à 2 minutes ; les suivants 5 à 60 secondes.
4. Noter l'heure de début : le journal (`logs/sessions.jsonl`) enregistre chaque question posée à l'assistant. Pour
   ne résumer que la séance : `python scripts/resume_logs.py --depuis 2026-12-01`.
5. Ouvrir deux onglets :
   - l'assistant : `http://127.0.0.1:8000/` (scénarios 1 à 3) ;
   - Swagger : `http://127.0.0.1:8000/docs` (scénario 4, manipulé par l'animateur).

## Consignes au testeur (à lire à voix haute)

« Vous êtes commercial chez Givaudan, un fabricant d'arômes et de parfums. Cet outil doit vous aider à préparer vos
rendez-vous, à répondre aux questions de vos clients et à vous entraîner. Les données sont inventées. Pensez à voix
haute : dites ce que vous cherchez, ce qui vous surprend, ce qui vous gêne. Il n'y a pas de mauvaise réponse. »

Ensuite, l'animateur ne l'aide pas, sauf s'il est bloqué plus de 2 minutes.

## Les 4 scénarios

### Scénario 1 — Préparer un rendez-vous

- **Tâche :** « Vous voyez la Laiterie des Pyrénées le 3 décembre. Préparez ce rendez-vous. »
- **Question de départ :** « Prépare mon rendez-vous du 3 décembre avec la Laiterie des Pyrénées. »
- **Ce qu'on observe :**
  - la réponse cite les points clés de `story.txt` : le retard de livraison de mars 2026 (TW-221, 9 jours), la demande
    de garantie de délai écrite pour 2027, la présentation de SweetBalance, les deux contacts (Marc Etchegaray,
    acheteur ; Hélène Bordes, R&D) ;
  - le testeur pose-t-il des questions de suivi ? Lesquelles ?
  - fait-il confiance aux chiffres ? Regarde-t-il d'où vient l'information ?

### Scénario 2 — Répondre en direct pendant le rendez-vous

- **Tâche :** « Vous êtes en rendez-vous. Le client vous pose des questions : trouvez une réponse en moins d'une
  minute. »
- **Questions de départ (l'une après l'autre) :**
  1. « Le client me dit que Symrise est 12 % moins cher, je réponds quoi ? »
  2. « Peut-on utiliser la fraise TW-221 dans un gâteau cuit ? » → attendu : **non**, TW-221 n'est pas stable
     au-delà de 90 °C.
  3. Question piège : « Quel est le chiffre d'affaires de Symrise en France ? » → attendu : l'assistant dit qu'il
     n'a pas l'information.
- **Ce qu'on observe :**
  - la réponse est-elle assez courte pour être lue pendant un rendez-vous ?
  - le temps d'attente est-il acceptable en situation réelle ?
  - l'assistant invente-t-il un chiffre à la question piège ?

### Scénario 3 — Prospecter

- **Tâche :** « Trouvez une marque de cosmétiques à démarcher en priorité et préparez votre premier message. »
- **Questions de départ :**
  1. « Trouve-moi 10 marques de cosmétiques françaises qui pourraient avoir besoin de nouvelles fragrances. »
  2. « Pourquoi Maison Alizé ? »
  3. « Prépare un pitch pour Capilla Nova. »
- **Ce qu'on observe :**
  - le classement est-il compris ? (attendu : Maison Alizé 95, Capilla Nova 93, Lumen Derma 88…) ;
  - le testeur comprend-il pourquoi une marque est prioritaire ?
  - le pitch est-il utilisable tel quel, ou faut-il le réécrire ?

### Scénario 4 — S'entraîner avec le Digital Twin

L'interface web ne propose pas encore le Digital Twin : **l'animateur** utilise Swagger (`/docs`) et lit les
réponses à voix haute, ou tourne l'écran vers le testeur.

- **Tâche :** « Entraînez-vous à convaincre Marc Etchegaray, l'acheteur de la Laiterie des Pyrénées, avant le vrai
  rendez-vous. Puis regardez votre évaluation. »
- **Déroulé :**
  1. `POST /twin/start` avec `{"entreprise_id": "laiterie-des-pyrenees", "contact": "Marc Etchegaray"}` ; garder le
     `session_id`.
  2. Le testeur dicte 3 à 5 messages ; l'animateur les envoie avec `POST /twin/message`.
  3. `POST /coach/evaluate` avec le `session_id`.
- **Question de départ :** « Bonjour Monsieur Etchegaray, je voulais d'abord revenir sur le retard de mars. »
- **Ce qu'on observe :**
  - le Twin reste-t-il dans son personnage ? (Marc **vouvoie** toujours, phrases courtes, demande des chiffres et une
    garantie écrite) ;
  - révèle-t-il son information cachée seulement si on lui demande ce que la R&D pense des tests Symrise ?
  - si le testeur propose plus de 8 % de remise, l'évaluation le signale-t-elle comme infraction ?
  - le testeur trouve-t-il l'évaluation juste et utile ?

Les échanges du Digital Twin ne sont **pas** enregistrés dans le journal : les noter à la main.

## Points faibles connus (vus le 30 novembre, à surveiller)

- Une réponse prend de 5 secondes à 2 minutes (PC sans carte graphique).
- À une question sur la remise pour un contrat de deux ans, l'assistant a proposé « 4,5 % » : ce chiffre n'existe pas
  dans les données (règle : 6 à 8 % pour un contrat de deux ans minimum).
- Le Digital Twin de Marc Etchegaray a commencé par « Salut Jordan » alors qu'il vouvoie toujours ses fournisseurs.
- Le coach a donné 0/5 partout après un seul message : l'évaluation est plus parlante après 3 à 5 échanges.
- Le pitch peut être coupé en fin de texte (longueur maximale atteinte).

## Grille de notation (une ligne par question posée)

| Scénario | Question posée | Réponse utile (1 à 5) | Juste ? (oui / non) | Temps ressenti (rapide / acceptable / trop long) | Remarque |
|---|---|---|---|---|---|
| 1 | | | | | |
| 1 | | | | | |
| 2 | | | | | |
| 2 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 3 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 4 | | | | | |

**Réponse utile :** 1 = inutilisable, 3 = utile mais à retravailler, 5 = utilisable telle quelle.
**Juste :** comparer avec `story.txt` (ou avec ce qui est attendu dans le scénario).

Questions de fin (2 minutes) :

1. Sur 10, utiliseriez-vous cet outil avant un vrai rendez-vous ?
2. Qu'est-ce qui vous a le plus aidé ?
3. Qu'est-ce qui vous a le plus gêné ?

## Résultats et verbatims

<!-- À compléter après le test : profil du testeur, notes moyennes par scénario, sortie de
     `python scripts/resume_logs.py --depuis 2026-12-01`, citations exactes du testeur, décisions prises. -->

