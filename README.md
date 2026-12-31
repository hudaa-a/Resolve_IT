# ResolvIT

Assistant de support informatique : diagnostic guidé, puis ticket priorisé si la panne persiste.

Les contrats communs sont dans `docs/CONTRATS.md`. Copier `.env.example` vers `.env` avant de lancer les services.

Toutes les commandes se lancent à la racine, environnement virtuel activé, sauf celles de `frontend/`.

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

Santé du backend : `GET http://127.0.0.1:8000/api/sante`.
