# Contrats communs

Ce document permet à l'équipe d'avancer en parallèle. Toute modification se décide à trois.

## 1. Vue d'ensemble

```
Navigateur (React, port 5173)
   | REST + jeton de session
Backend FastAPI (port 8000) --- core/ --- SQLite (data/resolvit.db)
   | appel Python                 |
Module ai/ (agent, RAG, Chroma)   |
   | MCP Streamable HTTP          |
   | + jeton court                |
Serveur MCP (port 8001) --------- core/
```

Le backend et le serveur MCP sont deux processus distincts. Les deux utilisent `core/`, donc les mêmes règles.

## 2. Énumérations

| Nom | Valeurs |
| --- | --- |
| role | `utilisateur`, `technicien`, `administrateur` |
| statut_ticket | `ouvert`, `en_cours`, `resolu`, `cloture`, `rouvert` |
| priorite | `P1`, `P2`, `P3`, `P4` |
| categorie | `reseau`, `vpn`, `messagerie`, `imprimante`, `compte`, `logiciel`, `materiel`, `securite` |
| etat_service | `operationnel`, `degrade`, `en_panne` |
| statut_incident | `en_cours`, `resolu` |
| statut_document | `propose`, `actif`, `obsolete` |
| systeme | `windows`, `macos`, `linux`, `tous` |

Numéros : tickets `INC-1021`, incidents globaux `PAN-007`, équipements `EQ-012`, documents `DOC-VPN-01`.

## 3. Règles de gestion

**Priorité.** Impact et urgence valent 1 (faible), 2 (moyen) ou 3 (élevé). Score = impact + urgence, plus 1 si le service est critique.

| Score | Priorité | Échéance cible |
| --- | --- | --- |
| 6 ou 7 | P1 | 4 h |
| 5 | P2 | 8 h |
| 4 | P3 | 24 h |
| 2 ou 3 | P4 | 72 h |

Impact 1 : une personne. Impact 2 : de 2 à 19 personnes. Impact 3 : 20 personnes ou plus, ou un site entier.
Un ticket de catégorie `securite` vaut au minimum P2. Les heures sont des heures calendaires. Le document de matrice du corpus reprend exactement ces valeurs.

**Transitions autorisées.**

| De | Vers |
| --- | --- |
| ouvert | en_cours, cloture |
| en_cours | resolu, cloture |
| resolu | cloture, rouvert |
| cloture | rouvert, dans les 7 jours suivant la clôture |
| rouvert | en_cours, cloture |

**Droits.**

- Utilisateur : ses équipements, ses tickets. Il peut créer, compléter, clôturer et rouvrir ses tickets.
- Technicien : les tickets qui lui sont affectés et la file non affectée. Il change le statut, consigne une intervention, modifie la priorité, réaffecte, propose un document.
- Administrateur : tout, plus le parc, les services, les comptes, les documents et le journal de l'agent.
- Le ticket d'un autre utilisateur renvoie `TICKET_INTROUVABLE`, pour ne pas révéler son existence.

**Doublon.** Une création est refusée avec `DOUBLON_INCIDENT` si un incident est en cours sur le même service et le même site. On propose alors l'opération `signaler_incident`, qui ajoute l'utilisateur aux personnes touchées sans créer de ticket.

## 4. Codes d'erreur

`EQUIPEMENT_INCONNU`, `EQUIPEMENT_NON_ATTRIBUE`, `TICKET_INTROUVABLE`, `TICKET_DEJA_CLOTURE`, `TRANSITION_INTERDITE`, `DELAI_REOUVERTURE_DEPASSE`, `DOUBLON_INCIDENT`, `IMPACT_INVALIDE`, `ACCES_REFUSE`, `DONNEES_INVALIDES`, `MCP_INDISPONIBLE`, `IA_INDISPONIBLE`.

- API REST : `{"code": "TICKET_INTROUVABLE", "message": "Phrase claire en français", "details": {}}`
- MCP : `ToolError("TICKET_INTROUVABLE: phrase claire en français")`

## 5. Outils MCP

URL `http://127.0.0.1:8001/mcp`, transport Streamable HTTP. Jeton JWT HS256 signé avec `MCP_JWT_SECRET`, durée 5 minutes : `sub` (identifiant utilisateur), `role`, `iss="resolvit-backend"`, `aud="resolvit-mcp"`.

| Outil | Type | Paramètres | Résultat |
| --- | --- | --- | --- |
| `rechercher_actifs_incidents` | lecture | `objet` (`equipement`, `service`, `incident`), `site?`, `etat?`, `periode_jours?`, `texte?` | liste : `identifiant`, `nom`, `etat`, `site`, `incident_associe` |
| `consulter_tickets` | lecture | `numero?`, `statut?`, `categorie?`, `periode_jours?` | liste : `numero`, `titre`, `priorite`, `statut`, `technicien`, `echeance`, `historique` |
| `evaluer_priorite` | lecture | `impact`, `urgence`, `service_id?`, `categorie?` | `priorite`, `echeance`, `explication` |
| `enregistrer_ticket` | écriture | `operation`, puis selon le cas `numero`, `titre`, `description`, `categorie`, `impact`, `urgence`, `priorite`, `equipement_id`, `service_id`, `symptomes`, `essais_realises`, `commentaire`, `technicien_id`, `incident_id` | `numero`, `statut`, `priorite`, `echeance`, `message` |

`operation` : `creer`, `completer`, `cloturer`, `rouvrir`, `signaler_incident`, `modifier_priorite`, `reaffecter`. Les deux dernières sont réservées au technicien et à l'administrateur.
À la création, `equipement_id` ou `service_id` est obligatoire. La priorité est toujours recalculée par le serveur avec la matrice ; si `priorite` est fournie et diffère, le serveur garde la sienne et le dit dans `message`.

## 6. Interface Python entre backend et module ai

```python
# ai/schemas.py
class ContexteUtilisateur(BaseModel):
    id: str
    nom: str
    role: Literal["utilisateur", "technicien", "administrateur"]
    site: str
    jeton_mcp: str            # ne jamais journaliser

class Source(BaseModel):
    document_id: str
    titre: str
    version: str
    etape: str | None
    extrait: str

class AppelOutil(BaseModel):
    nom: str
    parametres: dict
    resultat: str             # résumé lisible
    succes: bool
    duree_ms: int

class Confirmation(BaseModel):
    id: str
    operation: str
    resume: str               # phrase affichée à l'utilisateur
    parametres: dict

class ReponseAgent(BaseModel):
    message: str
    sources: list[Source] = []
    outils: list[AppelOutil] = []
    confirmation: Confirmation | None = None

# ai/service.py
async def discuter(conversation_id: str, message: str, ctx: ContexteUtilisateur) -> ReponseAgent
async def confirmer(conversation_id: str, confirmation_id: str, accepte: bool, ctx: ContexteUtilisateur) -> ReponseAgent

# ai/rag/recherche.py
class Passage(Source):
    contenu: str
    numero_etape: int | None
    score: float

def rechercher(question: str, systeme: str | None = None, k: int = 4) -> list[Passage]   # vide si rien de pertinent

# ai/client_mcp.py
def outils_mcp(ctx: ContexteUtilisateur) -> AsyncContextManager[list[BaseTool]]
# lève ErreurMetier("MCP_INDISPONIBLE") si le serveur ne répond pas

# ai/rag/index.py
def indexer_document(chemin: Path, meta: MetaDocument) -> int      # nombre de fragments, remplace l'ancien index
def retirer_document(document_id: str) -> None
```

`MetaDocument` : `document_id`, `titre`, `type`, `categorie`, `systeme`, `version`, `statut`.
`tests/faux_mcp.py` est un faux serveur MCP : mêmes quatre outils, mêmes paramètres, réponses fixes. Il permet de développer l'agent avant la fin du vrai serveur.
Le backend vérifie que la conversation appartient à l'utilisateur, enregistre les messages et les appels d'outils. Le module `ai` garde la mémoire de l'agent dans `data/agent.db`, avec `conversation_id` comme `thread_id`.
Tant qu'une confirmation est en attente, un nouveau message texte vaut refus, puis il est traité normalement.

Si `LLM_MODEL` commence par `openai:`, et seulement dans ce cas, `init_chat_model` reçoit `use_responses_api=True`. Le texte d'une réponse se lit avec `message.text`, jamais avec `message.content`.

## 7. API REST

Préfixe `/api`, jeton dans l'en-tête `Authorization: Bearer`. Champs JSON en français et en snake_case.

| Méthode et chemin | Rôle |
| --- | --- |
| `POST /auth/login`, `GET /auth/moi` | tous |
| `GET /tableau-de-bord` | tous : équipements, services, tickets ouverts, incidents en cours |
| `GET /equipements`, `GET /equipements/{id}` | utilisateur : les siens ; autres rôles : tous. La fiche inclut les logiciels installés |
| `POST /equipements`, `PATCH /equipements/{id}` | administrateur |
| `GET /services`, `PATCH /services/{id}` | lecture : tous ; écriture : administrateur |
| `GET /incidents?service=&site=&depuis=` | tous |
| `POST /incidents`, `PATCH /incidents/{id}` | technicien, administrateur |
| `POST /incidents/{id}/signaler` | tous : s'ajouter aux personnes touchées, sans ticket |
| `GET /tickets?statut=&priorite=&categorie=&tri=&page=` | selon les droits |
| `POST /tickets`, `GET /tickets/{numero}` | selon les droits |
| `POST /tickets/{numero}/statut` | `{statut, commentaire}` |
| `POST /tickets/{numero}/commentaires` | demandeur, technicien, administrateur |
| `POST /tickets/{numero}/interventions` | technicien |
| `PATCH /tickets/{numero}/affectation`, `PATCH /tickets/{numero}/priorite` | technicien, administrateur |
| `POST /tickets/evaluer-priorite` | tous |
| `GET /statistiques/tickets` | technicien, administrateur : par catégorie, priorité, statut |
| `GET /conversations`, `POST /conversations`, `GET /conversations/{id}` | tous, les siennes |
| `POST /conversations/{id}/messages` | `{message}` vers `ReponseAgent` |
| `POST /conversations/{id}/confirmation` | `{confirmation_id, accepte}` vers `ReponseAgent` |
| `GET /documents`, `POST /documents` (fichier + métadonnées) | technicien : crée en `propose` ; administrateur : crée en `actif` |
| `PATCH /documents/{id}`, `POST /documents/{id}/reindexer` | administrateur |
| `GET /utilisateurs`, `POST /utilisateurs`, `PATCH /utilisateurs/{id}` | administrateur |
| `GET /journal-agent` | administrateur |

## 8. Données de démonstration

12 utilisateurs, 3 techniciens et 1 administrateur en plus, 30 équipements, 8 services, 25 tickets `INC-1021` à `INC-1045`, sites Casablanca, Rabat et Marrakech. Les dates sont calculées par rapport au jour du lancement.

| Élément imposé | Pour tester |
| --- | --- |
| Imane, portable Windows, télétravail, service VPN critique et opérationnel | scénario 1 |
| Reda, `INC-1042`, Wi-Fi, clôturé hier | scénario 2 |
| Reda, `INC-1030`, Wi-Fi, clôturé il y a 20 jours | délai de réouverture dépassé |
| Lina, portable Windows | scénario 3 |
| Imane, `INC-1038`, en cours | requête 6 |
| Panne de messagerie en cours à Casablanca | requête 5 |
| Panne Wi-Fi en cours à Rabat, avec un utilisateur de Rabat | doublon |
| Imprimante au 2e étage à Casablanca, sans incident | requête 7 |

## 9. Variables d'environnement

`LLM_MODEL` (format `fournisseur:modele`, lu par `init_chat_model`), `GOOGLE_API_KEY`, `GROQ_API_KEY`, `OPENAI_API_KEY`, `EMBEDDING_MODEL` (défaut `intfloat/multilingual-e5-small`), `DATABASE_URL`, `CHROMA_DIR`, `JWT_SECRET`, `MCP_JWT_SECRET` (32 caractères minimum), `MCP_URL`, `VITE_API_URL`.

Si `LLM_MODEL` commence par `openai:`, `init_chat_model` reçoit `use_responses_api=True`, car `gpt-6-luna` n'accepte les outils dans Chat Completions que sans raisonnement.

## 10. Corpus documentaire

Chaque document est rédigé une fois, en Markdown, dans `data/corpus/sources/<document_id>.md`. `scripts/generer_corpus.py` produit ensuite les fichiers PDF, DOCX ou TXT et `data/corpus/manifest.json`. On ne modifie jamais ces fichiers générés à la main.

Sabrine rédige les 14 documents actifs et un document obsolète :

- Procédures : `DOC-VPN-01` (Windows), `DOC-VPN-02` (macOS), `DOC-WIFI-01`, `DOC-IMP-01`, `DOC-MSG-01`, et `DOC-VPN-00`, version obsolète de `DOC-VPN-01`.
- Installation : `DOC-POSTE-01`, `DOC-LOG-01`.
- Sécurité : `DOC-MDP-01`, `DOC-PHISH-01`, `DOC-CHARTE-01`.
- Service : `DOC-PRIO-01` (matrice), `DOC-TICKET-01` (clôture et réouverture), `DOC-SAUV-01`, `DOC-FAQ-01`.

`scripts/init_index.py` indexe les documents actifs et inscrit tous les documents du manifeste dans la base.

En-tête obligatoire :

```yaml
---
document_id: DOC-VPN-01
titre: Configurer le VPN sur Windows
type: procedure        # procedure, guide, politique, reference, faq
categorie: vpn         # catégorie de la section 2, ou generale
systeme: windows
version: "2.1"
statut: actif
format: pdf            # pdf, docx ou txt
---
```

Une procédure numérote ses étapes « Étape 1 : … ». Un avertissement s'écrit « Attention : … » dans l'étape concernée.

## 11. Commandes du projet

Ces commandes sont fixes, car le guide de l'équipe les utilise. Elles se lancent à la racine du dépôt, environnement virtuel activé, sauf celles de `frontend/`.

| Action | Commande |
| --- | --- |
| Installer Python | `python -m pip install -r requirements.txt` |
| Générer le corpus | `python -m scripts.generer_corpus` |
| Créer la base | `python -m scripts.init_db` (option `--reset` pour repartir de zéro) |
| Créer l'index | `python -m scripts.init_index` |
| Serveur MCP | `python -m mcp_server` |
| Essai du serveur MCP | `python -m mcp_server.essai` |
| Backend | `python -m uvicorn backend.main:app --reload --port 8000` |
| Tests Python | `python -m pytest` |
| Tests avec le vrai modèle | `python -m pytest -m llm` |
| Installer l'interface | `npm install`, dans `frontend/` |
| Lancer l'interface | `npm run dev`, dans `frontend/` |
| Vérifier l'interface | `npm run build`, dans `frontend/` |

Il y a un seul fichier `.env`, à la racine. Le backend, le serveur MCP et les scripts le chargent automatiquement, et Vite le lit avec `envDir: ".."`.
