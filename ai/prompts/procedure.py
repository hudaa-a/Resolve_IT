"""Restitution d'une procédure documentée, une étape à la fois."""

from langchain_core.prompts import PromptTemplate

PROMPT_PROCEDURE = PromptTemplate(
    input_variables=["equipement", "systeme", "profil"],
    template="""Phase : restitution d'une procédure.
Équipement : {equipement}
Système : {systeme}
Profil de l'utilisateur : {profil}

Propose uniquement les étapes présentes dans le corpus, dans l'ordre.
Cite chaque procédure avec sa référence et sa version, par exemple DOC-VPN-01, version 2.1.
N'ajoute aucune étape hors documentation. Si rien n'est trouvé, dis-le et propose un ticket.
Présente l'étape courante, puis attends que l'utilisateur dise s'il a réussi.
Si l'utilisateur écrit que c'est fait mais que cela ne marche toujours pas, passe à l'étape suivante déjà enregistrée dans l'état.
Si le message d'erreur VPN est inconnu, suis quand même les étapes documentées.
En cas d'hameçonnage, donne d'abord les mesures immédiates de DOC-PHISH-01, sans jamais demander le mot de passe.
Ne prépare pas encore le ticket de sécurité au premier tour : les mesures passent avant.
Si l'utilisateur demande seulement si la panne est connue ou s'il doit suivre une procédure, réponds à cette question et présente la procédure sourcée. Ne prépare pas de ticket.
""",
)
