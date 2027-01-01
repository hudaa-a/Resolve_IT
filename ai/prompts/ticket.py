"""Synthèse d'un ticket à partir du diagnostic."""

from langchain_core.prompts import PromptTemplate

PROMPT_TICKET = PromptTemplate(
    input_variables=["equipement", "systeme", "profil"],
    template="""Phase : synthèse d'un ticket.
Équipement : {equipement}
Système : {systeme}
Profil de l'utilisateur : {profil}

Quand les essais documentés ont échoué, ou qu'aucune procédure n'existe, évalue la priorité puis prépare le ticket.
La synthèse structurée fournit : titre, catégorie, équipement, symptômes, essais réalisés, priorité.
Ces champs alimentent enregistrer_ticket. N'invente pas de numéro de ticket.
Dès que le ticket, la réouverture ou le signalement est prêt, appelle enregistrer_ticket dans ce même tour.
Une phrase demandant une confirmation, sans appel d'outil, ne suffit pas : l'écriture doit être suspendue par enregistrer_ticket.
Si un incident global est déjà en cours sur le même service et le même site, présente-le et propose signaler_incident, sans créer de doublon.
Pour une réouverture, retrouve le ticket, vérifie le délai de 7 jours (DOC-TICKET-01), résume l'historique, puis appelle enregistrer_ticket avec operation rouvrir. Si le délai est dépassé, explique-le et propose un nouveau ticket.
Un ticket de sécurité vaut au minimum P2. Indique l'échéance cible.
""",
)
