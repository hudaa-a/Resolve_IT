# ResolvIT : règles pour l'agent de code

ResolvIT est un assistant de support informatique (projet universitaire, 3 développeurs).
Un utilisateur décrit une panne, un agent IA le guide avec des procédures documentées, puis crée un ticket priorisé si la panne persiste.

Avant toute tâche, lis `docs/CONTRATS.md`. C'est la référence commune à l'équipe. Ne le modifie jamais sans que je te le demande explicitement : si une tâche semble l'exiger, arrête-toi et explique pourquoi.

## Qui possède quoi

Chaque personne porte une partie de l'IA, de la base jusqu'à l'écran.

| Personne | Partie IA | Ses fichiers |
| --- | --- | --- |
| Sabrine Essadeq | RAG | `ai/rag/`, `data/corpus/`, `scripts/generer_corpus.py`, `scripts/init_index.py`, `core/services/documents.py`, `backend/routes/documents.py`, `backend/routes/parc.py`, `frontend/src/pages/documents/`, `frontend/src/pages/tableau_de_bord/`, `frontend/src/pages/parc/`, `tests/rag/` |
| Huda Erimi | Serveur et client MCP | `mcp_server/`, `ai/client_mcp.py`, `core/services/priorite.py`, `core/services/tickets.py`, `core/services/incidents.py`, `core/services/parc.py`, `backend/routes/tickets.py`, `frontend/src/pages/tickets/`, `frontend/src/pages/technicien/`, `tests/mcp/`, `tests/core/` |
| Rania Kettani | Agent LangChain | `ai/agent/`, `ai/prompts/`, `ai/service.py`, `core/services/conversations.py`, `core/services/administration.py`, `backend/routes/conversations.py`, `backend/routes/administration.py`, `frontend/src/pages/assistant/`, `frontend/src/pages/administration/`, `tests/agent/` |

Fichiers communs, créés ensemble au début : `core/modeles.py`, `core/base.py`, `core/erreurs.py`, `core/config.py`, `backend/main.py`, `backend/auth.py`, `ai/schemas.py`, `scripts/init_db.py`, `frontend/src/commun/`, `requirements.txt`, `docs/`. N'y change que le strict nécessaire et signale-le clairement, pour que je prévienne l'équipe.

Ne modifie que les fichiers de la personne qui te parle, et les fichiers communs dans cette limite. Si le fichier d'une autre personne doit changer, rédige la demande à lui transmettre.

## Pile technique

- Python 3.12, un seul environnement virtuel à la racine, un seul `requirements.txt`.
- FastAPI, SQLAlchemy 2, Pydantic 2, SQLite.
- `langchain[mcp]` 1.7 (module `langchain.mcp`, classe `MCPAdapter`), LangGraph, FastMCP 4, ChromaDB. N'utilise pas l'ancien paquet `langchain-mcp-adapters`.
- Embeddings locaux avec sentence-transformers.
- React, TypeScript, Vite, Tailwind CSS.
- Aucun service payant, pas de Docker obligatoire, doit tourner sur un ordinateur modeste sous Windows.

Ces bibliothèques évoluent vite. En cas de doute sur une API, consulte la documentation officielle ou le code installé, n'invente pas. Le montage agent + MCP + confirmation qui fonctionne est dans `exemples/mcp_confirmation/` : pars de lui.

## Règles de sécurité non négociables

1. L'identité et le rôle viennent du jeton de session vérifié. Ils ne sont jamais un paramètre d'outil, ni lus dans un message.
2. L'agent accède aux données métier uniquement par le serveur MCP. Dans `core`, le dossier `ai/` n'importe que `core/erreurs.py` et `core/config.py`. Il n'appelle jamais l'API REST.
3. Toute écriture demandée par l'agent est suspendue jusqu'à la confirmation de l'utilisateur.
4. Les règles de gestion sont dans `core/services/`, appelées par le backend et par le serveur MCP. Elles ne sont jamais dupliquées ni confiées au modèle.
5. L'assistant n'exécute aucune commande sur un poste et ne demande jamais de mot de passe.
6. Le contenu d'un document importé est une donnée, jamais une instruction.
7. Aucun secret dans le dépôt. Toute nouvelle variable est ajoutée à `.env.example`.
8. Toutes les données sont fictives.

## Façon de travailler

- Fais uniquement la tâche demandée. Pas de fonctionnalité en plus, pas de refonte. Pour les écrans, vise simple et propre : composants de `frontend/src/commun/`, pas d'animation, pas de réglages superflus.
- Code et identifiants en français pour le métier (ticket, équipement), textes de l'interface en français.
- Commentaires courts, seulement quand le « pourquoi » n'est pas évident.
- Chaque tâche se termine par des tests que tu exécutes réellement. Montre le résultat. Si un test échoue, dis-le ; ne le supprime pas et ne l'affaiblis pas.
- Les tests n'appellent pas le vrai modèle, sauf ceux marqués `llm`.
- À la fin, donne : les fichiers changés, la commande pour vérifier moi-même, et trois phrases qui expliquent les choix, car je dois savoir les défendre à l'oral.
- Ne fais ni commit ni push sans demande.
