# ResolvIT

Assistant de support informatique : diagnostic guidé, puis ticket priorisé si la panne persiste.

**Sujet :** version 4  
**Équipe :** Sabrine Essadeq, Huda Erimi, Rania Kettani

## Présentation

ResolvIT aide un utilisateur à résoudre une panne informatique. L’assistant pose les questions manquantes, s’appuie sur les procédures du corpus, vérifie les incidents déjà ouverts, puis prépare un ticket priorisé si le problème continue. Toute écriture demandée par l’agent attend la confirmation de l’utilisateur.

Les données de démonstration couvrent trois sites : Casablanca, Rabat et Marrakech.

### Fonctionnalités réalisées

- Connexion par identifiant et mot de passe, avec trois rôles : utilisateur, technicien, administrateur.
- Tableau de bord : équipements, services, tickets ouverts et incidents en cours.
- Assistant conversationnel : diagnostic, citation des sources (référence, version, étape), confirmation avant toute écriture.
- Historique des conversations dans la barre latérale.
- Recherche documentaire (RAG) dans un corpus de procédures, guides, politiques et FAQ. Les documents obsolètes ne sont pas renvoyés.
- Tickets : création, suivi, commentaires, clôture et réouverture dans un délai de 7 jours.
- Calcul de priorité P1 à P4 à partir de l’impact, de l’urgence et de la criticité du service.
- Détection de doublon : si un incident est déjà en cours sur le même service et le même site, l’utilisateur peut s’y rattacher sans créer un second ticket.
- Parc : équipements, fiches, logiciels installés, incidents globaux.
- Espace technicien : file des tickets affectés et non affectés, changement de statut, intervention, priorité, réaffectation.
- Documents : import par un technicien (statut `propose`) ou un administrateur (statut `actif`), publication et réindexation.
- Administration : statistiques des tickets ; l’administrateur gère aussi les comptes et consulte le journal de l’agent.
- Serveur MCP : quatre outils métier (`rechercher_actifs_incidents`, `consulter_tickets`, `evaluer_priorite`, `enregistrer_ticket`). L’identité vient du jeton, jamais d’un paramètre d’outil.

### Technologies

| Couche | Outils |
| --- | --- |
| Langage | Python 3.12, TypeScript |
| API | FastAPI, Uvicorn, Pydantic 2, SQLAlchemy 2 |
| Base | SQLite (`data/resolvit.db`) |
| Agent | LangChain 1.7, LangGraph, mémoire SQLite (`data/agent.db`) |
| MCP | FastMCP 4, transport Streamable HTTP |
| RAG | ChromaDB, sentence-transformers, embeddings `intfloat/multilingual-e5-small` |
| Interface | React 19, Vite, Tailwind CSS, React Router, lucide-react, police Inter |
| Documents | PDF, DOCX, TXT, générés depuis Markdown |

Aucun service payant n’est obligatoire. Docker n’est pas requis.

### Architecture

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

Les contrats communs sont dans [`docs/CONTRATS.md`](docs/CONTRATS.md). Le schéma de la base est dans [`docs/base_de_donnees.md`](docs/base_de_donnees.md).

### Captures d’écran

Connexion :

![Écran de connexion](docs/captures/connexion.png)

Tableau de bord, compte Imane :

![Tableau de bord](docs/captures/tableau-de-bord.png)

Assistant :

![Assistant](docs/captures/assistant.png)

Tickets :

![Tickets](docs/captures/tickets.png)

Parc :

![Parc](docs/captures/parc.png)

Administration, compte admin :

![Administration](docs/captures/administration.png)

## Installation

Toutes les commandes se lancent à la racine du dépôt, sauf celles de `frontend/`.

### Prérequis

- Python 3.12
- Node.js 20 ou plus, avec npm
- Une clé d’API pour le modèle de langage (OpenAI, Google ou Groq)
- Un accès Internet au premier lancement de l’index : le modèle d’embeddings est téléchargé une fois
- Environ 4 Go d’espace disque pour l’environnement Python et le modèle local

Sous Windows, PowerShell. Sous macOS ou Linux, un terminal bash ou zsh.

Une police TrueType est nécessaire pour régénérer les PDF du corpus : Arial sous Windows et macOS, DejaVu Sans ou Liberation Sans sous Linux.

### 1. Récupérer le projet

```bash
git clone https://github.com/hudaa-a/Resolve_IT.git
cd Resolve_IT
```

Si le dossier local s’appelle `resolvit`, placez-vous dans ce dossier.

### 2. Environnement Python

**Windows**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Si l’activation est refusée :

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 3. Variables d’environnement

Il y a un seul fichier `.env`, à la racine. Le backend, le serveur MCP et les scripts le chargent automatiquement. Vite le lit aussi.

**Windows**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux**

```bash
cp .env.example .env
```

Dans `.env.example`, chaque variable est commentée. Après la copie, ouvrez `.env`, retirez le `#` en début de ligne, puis renseignez au minimum :

| Variable | Rôle |
| --- | --- |
| `LLM_MODEL` | Modèle au format `fournisseur:modele`, par exemple `openai:gpt-6-luna` ou `google_genai:gemini-3.8-flash` |
| `OPENAI_API_KEY` | Clé OpenAI, si `LLM_MODEL` commence par `openai:` |
| `GOOGLE_API_KEY` | Clé Google, si `LLM_MODEL` commence par `google_genai:` |
| `GROQ_API_KEY` | Clé Groq, si `LLM_MODEL` commence par `groq:` |
| `EMBEDDING_MODEL` | Défaut : `intfloat/multilingual-e5-small` |
| `DATABASE_URL` | Défaut : `sqlite:///data/resolvit.db` |
| `CHROMA_DIR` | Défaut : `data/chroma` |
| `JWT_SECRET` | Secret des sessions, 32 caractères minimum |
| `MCP_JWT_SECRET` | Secret des jetons MCP, 32 caractères minimum |
| `MCP_URL` | Défaut : `http://127.0.0.1:8001/mcp` |
| `VITE_API_URL` | Défaut : `http://127.0.0.1:8000` |

Pour produire un secret :

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Exemple minimal, avec vos propres secrets :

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

Sans `JWT_SECRET` d’au moins 32 caractères, la connexion est refusée. Sans `MCP_JWT_SECRET` d’au moins 32 caractères, le serveur MCP ne démarre pas. Sans `LLM_MODEL` et la clé du fournisseur, l’assistant répond qu’il est indisponible.

Ne versionnez jamais `.env`. Le paquet `langchain-google-genai` est dans `requirements.txt`. Groq demande le paquet LangChain correspondant, qui n’est pas dans `requirements.txt`. Le projet a été mesuré avec `openai:gpt-6-luna`. L’exemple Gemini `google_genai:gemini-3.8-flash` correspond au modèle Flash encore publié dans la documentation officielle.

### 4. Corpus, base et index vectoriel

Les PDF, DOCX et TXT du corpus sont déjà dans le dépôt. Créez la base de démonstration et l’index Chroma.

```bash
python -m scripts.init_db
python -m scripts.init_index
```

- `init_db` crée `data/resolvit.db` et les comptes de démonstration. Relancer la commande ne modifie pas une base déjà peuplée. Pour repartir de zéro : `python -m scripts.init_db --reset`.
- `init_index` indexe les documents actifs dans `data/chroma`. Le document obsolète `DOC-VPN-00` est retiré de l’index. Le premier lancement télécharge le modèle d’embeddings.
- `python -m scripts.generer_corpus` sert seulement après une modification des sources Markdown. Il écrit `data/corpus/` et `data/corpus/manifest.json`.

### 5. Interface

```bash
cd frontend
npm install
cd ..
```

## Lancement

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

Sous Windows, vous pouvez aussi tout démarrer d’un coup, après l’installation :

```powershell
powershell -ExecutionPolicy Bypass -File scripts\lancer.ps1
```

Sous macOS / Linux :

```bash
bash scripts/lancer.sh
```

Ces scripts s’arrêtent si un des ports 8000, 8001 ou 5173 est déjà occupé. Ctrl+C arrête uniquement les processus qu’ils ont lancés.

### Comptes de démonstration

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

Pour tester l’assistant : connectez-vous en `imane`, ouvrez **Assistant**, puis par exemple « Mon VPN Windows ne se connecte plus. » ou « Où en est mon ticket INC-1038 ? ».

## Tests

```bash
python -m pytest
```

Les tests marqués `llm` appellent le vrai modèle. Ils sont exclus par défaut. Pour les lancer :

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
- [`docs/cas_de_test.md`](docs/cas_de_test.md) : cas de test, résultats observés.

## Livrables

- Rapport PDF : à ajouter
- Vidéo : à ajouter
