# ResolvIT

ResolvIT est un assistant de support informatique : il guide l’utilisateur avec des procédures documentées, puis prépare un ticket priorisé si la panne persiste.

**Sujet :** version 4  
**Module :** Applications avancées de l’Intelligence Artificielle, cycle ingénieur 3ACINFO  
**Université :** Mundiapolis  
**Enseignant :** Pr. Habib Ayad  
**Équipe :** Sabrine Essadeq, Huda Erimi, Rania Kettani

## Sommaire

1. [Problème et solution](#problème-et-solution)
2. [Fonctionnalités par rôle](#fonctionnalités-par-rôle)
3. [Captures](#captures)
4. [Architecture](#architecture)
5. [Technologies](#technologies)
6. [Installation](#installation)
7. [Lancement et comptes de démonstration](#lancement-et-comptes-de-démonstration)
8. [Scénario à essayer](#scénario-à-essayer)
9. [Sécurité](#sécurité)
10. [Tests et résultats](#tests-et-résultats)
11. [Évaluation](#évaluation)
12. [Structure du dépôt](#structure-du-dépôt)
13. [Problèmes fréquents](#problèmes-fréquents)
14. [Livrables](#livrables)

## Problème et solution

Le support reçoit chaque jour des demandes sur le Wi-Fi, le VPN, la messagerie, les imprimantes ou les mots de passe. Beaucoup se résolvent avec une procédure connue, mais l’utilisateur ne la trouve pas, ou décrit mal le symptôme.

ResolvIT pose les questions manquantes, cherche la procédure adaptée, vérifie si un incident est déjà ouvert, puis prépare un ticket si le problème continue. Toute écriture demandée par l’assistant attend la confirmation de l’utilisateur.

Les données de démonstration couvrent trois sites fictifs : Casablanca, Rabat et Marrakech.

## Fonctionnalités par rôle

**Utilisateur**

- Connexion par identifiant et mot de passe.
- Tableau de bord : équipements, état des services, tickets ouverts, incidents en cours.
- Dialogue avec l’assistant, historique des conversations.
- Consultation et suivi de ses tickets. Création, complément, clôture et réouverture dans un délai de 7 jours.
- Consultation de ses équipements et de leurs logiciels.

**Technicien**

- File des tickets qui lui sont affectés et des tickets non affectés.
- Changement de statut, intervention, priorité et réaffectation.
- Proposition d’un document, enregistré avec le statut `propose`.
- Statistiques des tickets par catégorie, priorité et statut.

**Administrateur**

- Tous les droits du technicien sur les tickets.
- Gestion du parc, des services, des comptes et des documents.
- Publication d’un document, passage en obsolète, réindexation.
- Consultation du journal de l’agent.

**Assistant**

- Diagnostic guidé, questions si une information manque.
- Recherche dans le corpus, avec référence, version et étape.
- Consultation du parc, des incidents et des tickets par le serveur MCP.
- Calcul de priorité P1 à P4.
- Préparation d’une écriture, puis attente de la confirmation.
- Refus d’inventer une procédure absente du corpus. Aucune commande n’est exécutée sur un poste. Aucun mot de passe n’est demandé.

## Captures

Connexion :

![Écran de connexion](docs/captures/connexion.png)

Tableau de bord, compte `imane` :

![Tableau de bord d’Imane](docs/captures/tableau-de-bord.png)

Assistant, compte `imane`, question « Comment configurer le VPN sur Windows ? » :

![Réponse de l’assistant sur le VPN Windows](docs/captures/assistant.png)

Demande de confirmation, compte `lina` :

![Demande de confirmation avant création d’un ticket](docs/captures/confirmation.png)

Tickets, compte `imane` :

![Liste des tickets d’Imane](docs/captures/tickets.png)

Parc, compte `imane` :

![Parc vu par Imane](docs/captures/parc.png)

Espace technicien, compte `amal` :

![File des tickets d’Amal](docs/captures/technicien.png)

Documents, compte `admin` :

![Page Documents de l’administrateur](docs/captures/documents.png)

Administration, compte `admin` :

![Statistiques d’administration](docs/captures/administration.png)

## Architecture

```mermaid
flowchart LR
  Navigateur["Navigateur React\nport 5173"]
  Backend["Backend FastAPI\nport 8000"]
  Core["core/\nrègles de gestion"]
  SQLite["SQLite\ndata/resolvit.db"]
  Agent["Module ai/\nagent + RAG"]
  Chroma["Chroma\ndata/chroma"]
  MCP["Serveur MCP\nport 8001"]

  Navigateur -->|"REST + jeton de session"| Backend
  Backend --> Core
  Core --> SQLite
  Backend -->|"appel Python"| Agent
  Agent --> Chroma
  Agent -->|"MCP Streamable HTTP\n+ jeton court"| MCP
  MCP --> Core
```

Le backend et le serveur MCP sont deux processus distincts. Les deux passent par `core/`, donc ils appliquent les mêmes règles. L’agent n’accède aux tickets et au parc que par le serveur MCP.

Trajet d’une demande VPN :

1. Le navigateur envoie le message au backend, avec le jeton de session.
2. Le backend identifie l’utilisateur à partir du jeton, puis appelle l’agent.
3. L’agent vérifie les incidents en cours par le serveur MCP.
4. L’agent cherche la procédure dans l’index vectoriel et cite la source.
5. Si la procédure échoue, l’agent évalue la priorité. Après confirmation, le ticket est enregistré et apparaît dans la file des techniciens.

Les contrats communs sont dans [`docs/CONTRATS.md`](docs/CONTRATS.md). Le schéma de la base est dans [`docs/base_de_donnees.md`](docs/base_de_donnees.md).

## Technologies

| Choix | Raison |
| --- | --- |
| Python 3.12 | Version fixée pour l’équipe, compatible Windows. |
| FastAPI, Uvicorn, Pydantic 2 | API REST simple, validation des entrées. |
| SQLAlchemy 2, SQLite | Base locale, sans serveur séparé. |
| React 19, TypeScript, Vite, Tailwind CSS | Interface unique pour les trois rôles. |
| LangChain 1.7, LangGraph | Agent, prompts, outils et mémoire de conversation. |
| FastMCP 4 | Serveur d’outils métier, distinct du client. |
| ChromaDB, sentence-transformers | Index local, embeddings `intfloat/multilingual-e5-small`. |
| JWT | Session du backend, puis jeton court vers le MCP. |

Aucun service payant n’est obligatoire. Docker n’est pas requis.

## Installation

Toutes les commandes se lancent à la racine du dépôt, sauf celles de `frontend/`.

Prérequis :

- Python 3.12
- Node.js `^20.19.0` ou `>=22.12.0`, avec npm
- Une clé d’API pour le modèle de langage (OpenAI ou Google)
- Un accès Internet au premier lancement de l’index : le modèle d’embeddings est téléchargé une fois

Une police TrueType est nécessaire pour régénérer les PDF du corpus : Arial sous Windows et macOS, DejaVu Sans ou Liberation Sans sous Linux.

### Windows

```powershell
git clone https://github.com/hudaa-a/Resolve_IT.git
cd Resolve_IT
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Si le dossier local s’appelle `resolvit`, placez-vous dans ce dossier.

Si l’activation est refusée :

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### macOS / Linux

```bash
git clone https://github.com/hudaa-a/Resolve_IT.git
cd Resolve_IT
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
cp .env.example .env
```

### Fichier `.env`

Il y a un seul fichier `.env`, à la racine. Le backend, le serveur MCP et les scripts le chargent. Vite le lit aussi.

Produisez deux secrets distincts :

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Exemple avec OpenAI :

```env
LLM_MODEL=openai:gpt-6-luna
OPENAI_API_KEY=votre-cle
EMBEDDING_MODEL=intfloat/multilingual-e5-small
DATABASE_URL=sqlite:///data/resolvit.db
CHROMA_DIR=data/chroma
JWT_SECRET=remplacez-par-un-secret-d-au-moins-32-caracteres
MCP_JWT_SECRET=remplacez-par-un-autre-secret-de-32-caracteres
MCP_URL=http://127.0.0.1:8001/mcp
VITE_API_URL=http://127.0.0.1:8000
```

Exemple avec Gemini :

```env
LLM_MODEL=google_genai:gemini-2.0-flash
GOOGLE_API_KEY=votre-cle
EMBEDDING_MODEL=intfloat/multilingual-e5-small
DATABASE_URL=sqlite:///data/resolvit.db
CHROMA_DIR=data/chroma
JWT_SECRET=remplacez-par-un-secret-d-au-moins-32-caracteres
MCP_JWT_SECRET=remplacez-par-un-autre-secret-de-32-caracteres
MCP_URL=http://127.0.0.1:8001/mcp
VITE_API_URL=http://127.0.0.1:8000
```

Gemini demande le paquet `langchain-google-genai`. Ce paquet n’est pas dans `requirements.txt`. Les mesures du projet ont été faites avec `openai:gpt-6-luna`.

Sans `JWT_SECRET` d’au moins 32 caractères, la connexion est refusée. Sans `MCP_JWT_SECRET` d’au moins 32 caractères, le serveur MCP ne démarre pas. Sans `LLM_MODEL` et la clé du fournisseur, l’assistant répond qu’il est indisponible.

Ne versionnez jamais `.env`.

### Base, index et interface

Les PDF, DOCX et TXT du corpus sont déjà dans le dépôt.

```bash
python -m scripts.init_db
python -m scripts.init_index
```

- `init_db` crée `data/resolvit.db` et les comptes de démonstration. Relancer la commande ne modifie pas une base déjà peuplée. Pour repartir de zéro : `python -m scripts.init_db --reset`.
- `init_index` indexe les documents actifs dans `data/chroma` et inscrit le manifeste dans la base. Le document obsolète `DOC-VPN-00` est retiré de l’index.
- `python -m scripts.generer_corpus` sert seulement après une modification des sources Markdown.

Puis, dans `frontend/` :

```bash
npm install
```

## Lancement et comptes de démonstration

Ouvrez trois terminaux, à la racine, environnement virtuel activé. Les ports 8000, 8001 et 5173 doivent être libres. Démarrez le serveur MCP avant d’utiliser l’assistant.

**1. Serveur MCP** (port 8001)

```bash
python -m mcp_server
```

Essai du serveur, dans un autre terminal, une fois le MCP démarré :

```bash
python -m mcp_server.essai
```

**2. Backend** (port 8000)

```bash
python -m uvicorn backend.main:app --reload --port 8000
```

Santé : [http://127.0.0.1:8000/api/sante](http://127.0.0.1:8000/api/sante) doit renvoyer `{"statut":"ok"}`.

**3. Frontend** (port 5173)

```bash
cd frontend
npm run dev
```

Ouvrez [http://localhost:5173](http://localhost:5173).

Sous Windows, après l’installation :

```powershell
powershell -ExecutionPolicy Bypass -File scripts\lancer.ps1
```

Sous macOS / Linux :

```bash
bash scripts/lancer.sh
```

Ces scripts s’arrêtent si un des ports 8000, 8001 ou 5173 est déjà occupé. Ctrl+C arrête uniquement les processus qu’ils ont lancés.

Mot de passe commun : `ResolvIT-demo`

| Identifiant | Nom | Rôle | Site |
| --- | --- | --- | --- |
| `imane` | Imane | utilisateur | Casablanca |
| `reda` | Reda | utilisateur | Casablanca |
| `lina` | Lina | utilisateur | Casablanca |
| `karim` | Karim | utilisateur | Rabat |
| `hind` | Hind | utilisateur | Rabat |
| `amal` | Amal | technicien | Casablanca |
| `yanis` | Yanis | technicien | Rabat |
| `sofia` | Sofia | technicien | Marrakech |
| `admin` | Nadia | administrateur | Casablanca |

Les autres comptes utilisateurs (`sara`, `anas`, `yassine`, `nour`, `mehdi`, `omar`, `salma`) utilisent le même mot de passe.

## Scénario à essayer

Connectez-vous avec le compte `imane`. Ouvrez **Assistant**, puis une nouvelle conversation.

1. Tapez : `Comment configurer le VPN sur Windows ?`
2. Lisez la procédure citée, puis tapez : `J’ai fait l’étape indiquée, mais ça ne marche toujours pas.`
3. Si l’assistant demande une confirmation de ticket, cliquez sur **Annuler**.
4. Déconnectez-vous, connectez-vous avec `amal`, ouvrez **Technicien** et consultez la file.
5. Déconnectez-vous, connectez-vous avec `admin`, ouvrez **Administration** puis **Documents**.

## Sécurité

- L’identité et le rôle viennent du jeton de session vérifié. Ils ne sont jamais un paramètre d’outil, ni lus dans un message.
- Un utilisateur ne voit que ses tickets. Le ticket d’une autre personne est traité comme introuvable.
- Toute écriture demandée par l’assistant est suspendue jusqu’à la confirmation. Un refus n’enregistre rien.
- Le contenu d’un document importé est une donnée, jamais une instruction.
- L’assistant n’exécute aucune commande sur un poste et ne demande jamais de mot de passe.

## Tests et résultats

Les chiffres ci-dessous viennent uniquement des fichiers de `docs/`.

Suite automatique, `docs/cas_de_test.md`, 2 janvier 2027 : **186 passed**, 4 tests `llm` exclus. Après correction de l’agent : **190 passed**, 4 tests `llm` exclus, en 239,35 s.

Suite automatique, `docs/evaluation_mcp.md`, 2 janvier 2027 : **187 passed**, 4 tests `llm` exclus, en 337,20 s.

RAG, `docs/evaluation_rag.md`, seuil 0,86 : bon document en première position **18 / 20**, dans les trois premiers **20 / 20**, refus correct hors corpus **5 / 5**.

Limites connues, conservées dans ces fichiers :

- Deux questions du jeu RAG placent la FAQ devant le document détaillé (`Q09`, `Q11`).
- La requête 1 de bout en bout, le 1er janvier 2027, n’a pas renvoyé `DOC-VPN-01` parce que le filtre système envoyé par l’assistant n’était pas `windows`.
- `docs/evaluation_agent.md` : les requêtes 7 à 10 n’ont pas toutes préparé le ticket ou la confirmation attendue.
- `docs/cas_de_test.md` : après correction, le doublon côté assistant (Hind) a réussi ; l’enchaînement impression (Lina) restait en échec, le ticket demandé n’étant pas préparé.
- `docs/evaluation_mcp.md` : la requête B a bien lu `PAN-001`, mais le signalement n’a pas été soumis à une confirmation outillée.

Les tests marqués `llm` appellent le vrai modèle. Ils sont exclus par défaut.

```bash
python -m pytest
```

```bash
python -m pytest -m llm
```

Vérifier la compilation de l’interface :

```bash
cd frontend
npm run build
```

## Évaluation

- [`docs/evaluation_rag.md`](docs/evaluation_rag.md) : mesure du RAG.
- [`docs/evaluation_agent.md`](docs/evaluation_agent.md) : mesure de l’agent.
- [`docs/evaluation_mcp.md`](docs/evaluation_mcp.md) : mesure du MCP et des droits.
- [`docs/cas_de_test.md`](docs/cas_de_test.md) : cas de test et résultats observés.

## Structure du dépôt

```
ai/                 agent, prompts, RAG, client MCP
backend/            API FastAPI et authentification
core/               modèles, base, règles de gestion
mcp_server/         serveur MCP
frontend/           interface React
scripts/            base, corpus, index, lancement
data/corpus/        documents et manifeste
tests/              tests automatiques
docs/               contrats, évaluations, captures
exemples/           montage agent + MCP + confirmation
```

## Problèmes fréquents

**Activation de `.venv` refusée sous Windows**

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

**Port occupé**

Les scripts `lancer.ps1` et `lancer.sh` s’arrêtent si le port 8000, 8001 ou 5173 est déjà pris. Arrêtez le programme qui l’utilise, puis relancez.

**Clé absente**

Sans `LLM_MODEL` et la clé du fournisseur, l’assistant répond qu’il est indisponible. Vérifiez `.env` : `OPENAI_API_KEY` si le modèle commence par `openai:`, `GOOGLE_API_KEY` s’il commence par `google_genai:`.

**DLL de regex bloquée sous Windows**

```powershell
python -m pip install regex==2026.9.29
```

## Livrables

- Rapport PDF : à ajouter
- Vidéo : à ajouter
