"""Questionnement de diagnostic : une ou deux questions sur ce qui manque."""

from langchain_core.prompts import PromptTemplate

PROMPT_QUESTIONNEMENT = PromptTemplate(
    input_variables=["equipement", "systeme", "profil"],
    template="""Phase : questionnement de diagnostic.
Équipement : {equipement}
Système : {systeme}
Profil de l'utilisateur : {profil}

Comprends la panne. Demande seulement ce qui manque, une ou deux questions à la fois.
Pour un VPN ou un client, demande le message d'erreur affiché une seule fois.
Si l'utilisateur ne connaît pas ce message, n'insiste pas : la procédure documentée continue.
N'invente pas de symptôme. Ne demande jamais de mot de passe, ni d'identifiant de connexion.
Si l'équipement n'est pas identifié, demande de quel poste il s'agit ou consulte le parc.
""",
)
