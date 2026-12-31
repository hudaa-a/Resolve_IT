"""Erreurs métier. Le code est stable ; le message est une phrase claire en français."""

MESSAGES = {
    "EQUIPEMENT_INCONNU": "Cet équipement est introuvable.",
    "EQUIPEMENT_NON_ATTRIBUE": "Cet équipement ne vous est pas attribué.",
    "TICKET_INTROUVABLE": "Ce ticket est introuvable.",
    "TICKET_DEJA_CLOTURE": "Ce ticket est déjà clôturé.",
    "TRANSITION_INTERDITE": "Ce changement de statut n'est pas autorisé.",
    "DELAI_REOUVERTURE_DEPASSE": "Le délai de réouverture de sept jours est dépassé.",
    "DOUBLON_INCIDENT": "Un incident est déjà en cours sur ce service et ce site.",
    "IMPACT_INVALIDE": "L'impact indiqué n'est pas valide.",
    "ACCES_REFUSE": "Accès refusé.",
    "DONNEES_INVALIDES": "Les données envoyées sont invalides.",
    "MCP_INDISPONIBLE": "Le serveur MCP ne répond pas.",
    "IA_INDISPONIBLE": "L'assistant est indisponible.",
}


class ErreurMetier(Exception):
    def __init__(self, code: str, message: str = "", details: dict | None = None):
        self.code = code
        self.message = message or MESSAGES.get(code, code)
        self.details = details or {}
        super().__init__(f"{self.code}: {self.message}")
