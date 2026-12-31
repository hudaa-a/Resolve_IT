# Montage de référence : agent LangChain, MCP et confirmation

Exécuté le 31/12/2026 avec Python 3.12.3, `langchain` 1.7.1 et `fastmcp` 4.2.12, sans clé d'API (faux modèle).

    pip install "langchain[mcp]" langgraph-checkpoint-sqlite pyjwt
    python serveur.py      # premier terminal
    python client.py       # second terminal

Ce que cela démontre :

- l'identité arrive au serveur MCP par un jeton signé, pas par un paramètre de l'outil ;
- l'agent s'arrête avant l'écriture (`__interrupt__`), et reprend après rechargement depuis SQLite ;
- avec « reject », l'outil n'est jamais exécuté ;
- une `ToolError` revient à l'agent comme message d'erreur exploitable ;
- jeton invalide ou serveur arrêté : une exception est levée, à convertir en `MCP_INDISPONIBLE`.

Code d'exemple à adapter : la clé de signature y est écrite en dur, elle doit venir de `.env` dans le projet.
