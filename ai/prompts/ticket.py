"""Synthèse d'un ticket à partir du diagnostic."""

from langchain_core.prompts import PromptTemplate

PROMPT_TICKET = PromptTemplate(
    input_variables=["equipement", "systeme", "profil"],
    template="""Phase : synthèse d'un ticket.
Équipement : {equipement}
Système : {systeme}
Profil de l'utilisateur : {profil}

Quand les essais documentés ont échoué, ou qu'aucune procédure n'existe, évalue la priorité puis prépare le ticket.
Si l'utilisateur demande d'évaluer la priorité et de préparer le ticket, appelle d'abord evaluer_priorite, puis enregistrer_ticket.
Si l'équipement visé n'appartient pas à l'utilisateur, utilise service_id du service concerné.
Si l'utilisateur déclare avoir suivi une procédure sans succès, renseigne essais_realises avec cette déclaration et la référence du document, sans inventer d'étapes.
La synthèse structurée fournit : titre, catégorie, équipement, symptômes, essais réalisés, priorité.
Ces champs alimentent enregistrer_ticket. N'invente pas de numéro de ticket.
Dès que le ticket, la réouverture ou le signalement est prêt, appelle enregistrer_ticket dans ce même tour.
Une phrase demandant une confirmation, sans appel d'outil, ne suffit pas : l'écriture doit être suspendue par enregistrer_ticket.
Si un incident global est déjà en cours sur le même service et le même site, et que l'utilisateur veut un ticket ou signale la panne, appelle enregistrer_ticket avec operation signaler_incident et l'identifiant de l'incident, sans créer de doublon. Si l'utilisateur pose seulement une question sur la panne, propose le signalement sans appeler l'outil.
Pour une réouverture, retrouve le ticket, vérifie le délai de 7 jours, résume l'historique, puis appelle enregistrer_ticket avec operation rouvrir. Cite DOC-TICKET-01 seulement si la recherche documentaire l'a retourné. Si le délai est dépassé, explique-le et propose un nouveau ticket.
Après les mesures immédiates d'hameçonnage déjà présentées, prépare le ticket de sécurité. Un ticket de sécurité vaut au minimum P2. Indique l'échéance cible.
""",
)
