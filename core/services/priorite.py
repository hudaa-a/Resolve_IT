"""Matrice de priorité de la section 3. Score = impact + urgence, +1 si le service est critique."""

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from core.erreurs import ErreurMetier
from core.modeles import (
    Categorie,
    Priorite,
    PrioriteMatrice,
    Service,
    Utilisateur,
    maintenant_utc,
)

# Repli si la table priorites n'est pas encore peuplée.
_MATRICE = {
    2: (Priorite.P4, 72),
    3: (Priorite.P4, 72),
    4: (Priorite.P3, 24),
    5: (Priorite.P2, 8),
    6: (Priorite.P1, 4),
    7: (Priorite.P1, 4),
}

_LIBELLE_NIVEAU = {1: "faible", 2: "moyen", 3: "élevé"}
_LIBELLE_IMPACT = {
    1: "une personne",
    2: "de 2 à 19 personnes",
    3: "20 personnes ou plus, ou un site entier",
}
_ORDRE = {Priorite.P1: 1, Priorite.P2: 2, Priorite.P3: 3, Priorite.P4: 4}


def heures_pour_priorite(priorite: Priorite | str) -> int:
    valeur = Priorite(priorite) if not isinstance(priorite, Priorite) else priorite
    for _score, (prio, heures) in _MATRICE.items():
        if prio == valeur:
            return heures
    raise ErreurMetier("DONNEES_INVALIDES", "La priorité indiquée n'est pas valide.")


def _exiger_niveau(valeur: int, code: str, nom: str) -> int:
    if valeur not in (1, 2, 3):
        raise ErreurMetier(code, f"{nom} doit valoir 1, 2 ou 3.")
    return valeur


def _categorie(categorie: Categorie | str | None) -> Categorie | None:
    if categorie is None or categorie == "":
        return None
    try:
        return Categorie(categorie)
    except ValueError as exc:
        raise ErreurMetier("DONNEES_INVALIDES", "La catégorie indiquée n'est pas valide.") from exc


def _ligne_matrice(session: Session | None, score: int) -> tuple[Priorite, int]:
    if session is not None:
        ligne = session.get(PrioriteMatrice, score)
        if ligne is not None:
            return ligne.priorite, ligne.echeance_heures
    if score not in _MATRICE:
        raise ErreurMetier("DONNEES_INVALIDES", "Le score de priorité est hors matrice.")
    return _MATRICE[score]


def evaluer_priorite(
    session: Session,
    utilisateur: Utilisateur,
    impact: int,
    urgence: int,
    service_id: str | None = None,
    categorie: Categorie | str | None = None,
    maintenant: datetime | None = None,
) -> dict:
    """Calcule priorité, échéance et une explication lisible. Tout rôle authentifié peut évaluer."""
    if utilisateur is None:
        raise ErreurMetier("ACCES_REFUSE")

    impact = _exiger_niveau(impact, "IMPACT_INVALIDE", "L'impact")
    urgence = _exiger_niveau(urgence, "DONNEES_INVALIDES", "L'urgence")
    cat = _categorie(categorie)

    service = None
    critique = False
    if service_id:
        service = session.get(Service, service_id)
        if service is None:
            raise ErreurMetier("DONNEES_INVALIDES", "Le service indiqué est introuvable.")
        critique = bool(service.critique)

    score = impact + urgence + (1 if critique else 0)
    priorite, heures = _ligne_matrice(session, score)

    phrases = [
        f"Impact {impact} ({_LIBELLE_IMPACT[impact]}, niveau {_LIBELLE_NIVEAU[impact]})",
        f"urgence {urgence} (niveau {_LIBELLE_NIVEAU[urgence]})",
        f"score {impact + urgence}",
    ]
    if critique and service is not None:
        phrases.append(f"service {service.nom} critique : +1, score {score}")
    else:
        phrases.append(f"score retenu {score}")

    if cat == Categorie.securite and _ORDRE[priorite] > _ORDRE[Priorite.P2]:
        priorite, heures = Priorite.P2, 8
        phrases.append("catégorie sécurité : priorité minimale P2")

    instant = maintenant or maintenant_utc()
    echeance = instant + timedelta(hours=heures)
    phrases.append(f"priorité {priorite.value}, échéance {heures} heures calendaires")
    explication = ". ".join(phrases) + "."

    return {
        "priorite": priorite.value,
        "echeance": echeance,
        "echeance_heures": heures,
        "score": score,
        "explication": explication,
    }
