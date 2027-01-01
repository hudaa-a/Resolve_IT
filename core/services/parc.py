"""Parc : équipements, logiciels et services, en lecture et en modification."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from core.erreurs import ErreurMetier
from core.modeles import (
    Equipement,
    EquipementLogiciel,
    EtatService,
    Logiciel,
    Role,
    Service,
    Site,
    Systeme,
    Utilisateur,
)


def _charger_utilisateur(session: Session, utilisateur: Utilisateur) -> Utilisateur:
    if utilisateur is None:
        raise ErreurMetier("ACCES_REFUSE")
    charge = session.get(Utilisateur, utilisateur.id)
    if charge is None:
        raise ErreurMetier("ACCES_REFUSE")
    return charge


def _exiger_admin(utilisateur: Utilisateur) -> None:
    if utilisateur.role != Role.administrateur:
        raise ErreurMetier("ACCES_REFUSE")


def _options_equipement():
    return (
        joinedload(Equipement.site),
        joinedload(Equipement.utilisateur),
        selectinload(Equipement.logiciels),
    )


def _peut_voir_equipement(utilisateur: Utilisateur, equipement: Equipement) -> bool:
    if utilisateur.role in (Role.technicien, Role.administrateur):
        return True
    return equipement.utilisateur_id == utilisateur.id


def lister_equipements(
    session: Session,
    utilisateur: Utilisateur,
    site_id: str | None = None,
    etat: str | None = None,
    texte: str | None = None,
) -> list[Equipement]:
    utilisateur = _charger_utilisateur(session, utilisateur)
    requete = select(Equipement).options(*_options_equipement()).order_by(Equipement.id)
    if utilisateur.role == Role.utilisateur:
        requete = requete.where(Equipement.utilisateur_id == utilisateur.id)
    elif utilisateur.role not in (Role.technicien, Role.administrateur):
        raise ErreurMetier("ACCES_REFUSE")
    if site_id:
        requete = requete.where(Equipement.site_id == site_id)
    if etat:
        try:
            requete = requete.where(Equipement.etat == EtatService(etat))
        except ValueError as exc:
            raise ErreurMetier("DONNEES_INVALIDES", "L'état indiqué n'est pas valide.") from exc
    if texte:
        motif = f"%{texte.strip()}%"
        requete = requete.where(Equipement.nom.ilike(motif))
    return list(session.scalars(requete).unique())


def obtenir_equipement(
    session: Session, utilisateur: Utilisateur, equipement_id: str
) -> Equipement:
    utilisateur = _charger_utilisateur(session, utilisateur)
    equipement = session.scalar(
        select(Equipement)
        .options(*_options_equipement())
        .where(Equipement.id == equipement_id)
    )
    if equipement is None:
        raise ErreurMetier("EQUIPEMENT_INCONNU")
    if not _peut_voir_equipement(utilisateur, equipement):
        raise ErreurMetier("EQUIPEMENT_NON_ATTRIBUE")
    return equipement


def _prochain_id_equipement(session: Session) -> str:
    ids = session.scalars(select(Equipement.id)).all()
    maximum = 0
    for identifiant in ids:
        if identifiant.startswith("EQ-"):
            try:
                maximum = max(maximum, int(identifiant[3:]))
            except ValueError:
                continue
    return f"EQ-{maximum + 1:03d}"


def _systeme(valeur: Systeme | str) -> Systeme:
    try:
        return Systeme(valeur)
    except ValueError as exc:
        raise ErreurMetier("DONNEES_INVALIDES", "Le système indiqué n'est pas valide.") from exc


def _etat(valeur: EtatService | str) -> EtatService:
    try:
        return EtatService(valeur)
    except ValueError as exc:
        raise ErreurMetier("DONNEES_INVALIDES", "L'état indiqué n'est pas valide.") from exc


def creer_equipement(
    session: Session,
    utilisateur: Utilisateur,
    nom: str,
    type: str,
    systeme: Systeme | str,
    site_id: str,
    utilisateur_id: str | None = None,
    emplacement: str | None = None,
    etat: EtatService | str = EtatService.operationnel,
) -> Equipement:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)
    if not nom or not nom.strip() or not type or not str(type).strip():
        raise ErreurMetier("DONNEES_INVALIDES", "Le nom et le type sont obligatoires.")
    if session.get(Site, site_id) is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Le site indiqué est introuvable.")
    if utilisateur_id and session.get(Utilisateur, utilisateur_id) is None:
        raise ErreurMetier("DONNEES_INVALIDES", "L'utilisateur indiqué est introuvable.")

    dernier_erreur: Exception | None = None
    for _ in range(8):
        equipement = Equipement(
            id=_prochain_id_equipement(session),
            nom=nom.strip(),
            type=str(type).strip(),
            systeme=_systeme(systeme),
            site_id=site_id,
            utilisateur_id=utilisateur_id,
            emplacement=emplacement,
            etat=_etat(etat),
        )
        session.add(equipement)
        try:
            session.commit()
            return obtenir_equipement(session, utilisateur, equipement.id)
        except IntegrityError as exc:
            dernier_erreur = exc
            session.rollback()
            utilisateur = _charger_utilisateur(session, utilisateur)
    raise ErreurMetier(
        "DONNEES_INVALIDES",
        "Impossible d'attribuer un identifiant d'équipement.",
        details={"cause": str(dernier_erreur) if dernier_erreur else ""},
    )


def modifier_equipement(
    session: Session,
    utilisateur: Utilisateur,
    equipement_id: str,
    nom: str | None = None,
    type: str | None = None,
    systeme: Systeme | str | None = None,
    site_id: str | None = None,
    utilisateur_id: str | None = None,
    emplacement: str | None = None,
    etat: EtatService | str | None = None,
    detacher_utilisateur: bool = False,
) -> Equipement:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)
    equipement = obtenir_equipement(session, utilisateur, equipement_id)
    if nom is not None:
        if not nom.strip():
            raise ErreurMetier("DONNEES_INVALIDES", "Le nom est obligatoire.")
        equipement.nom = nom.strip()
    if type is not None:
        equipement.type = type.strip()
    if systeme is not None:
        equipement.systeme = _systeme(systeme)
    if site_id is not None:
        if session.get(Site, site_id) is None:
            raise ErreurMetier("DONNEES_INVALIDES", "Le site indiqué est introuvable.")
        equipement.site_id = site_id
    if detacher_utilisateur:
        equipement.utilisateur_id = None
    elif utilisateur_id is not None:
        if session.get(Utilisateur, utilisateur_id) is None:
            raise ErreurMetier("DONNEES_INVALIDES", "L'utilisateur indiqué est introuvable.")
        equipement.utilisateur_id = utilisateur_id
    if emplacement is not None:
        equipement.emplacement = emplacement
    if etat is not None:
        equipement.etat = _etat(etat)
    session.commit()
    return obtenir_equipement(session, utilisateur, equipement_id)


def lister_logiciels(session: Session, utilisateur: Utilisateur) -> list[Logiciel]:
    _charger_utilisateur(session, utilisateur)
    return list(session.scalars(select(Logiciel).order_by(Logiciel.id)))


def _prochain_id_logiciel(session: Session) -> str:
    ids = session.scalars(select(Logiciel.id)).all()
    maximum = 0
    for identifiant in ids:
        if identifiant.startswith("LOG-"):
            try:
                maximum = max(maximum, int(identifiant[4:]))
            except ValueError:
                continue
    return f"LOG-{maximum + 1:03d}"


def creer_logiciel(
    session: Session,
    utilisateur: Utilisateur,
    nom: str,
    version: str,
) -> Logiciel:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)
    if not nom or not nom.strip() or not version or not version.strip():
        raise ErreurMetier("DONNEES_INVALIDES", "Le nom et la version sont obligatoires.")
    logiciel = Logiciel(id=_prochain_id_logiciel(session), nom=nom.strip(), version=version.strip())
    session.add(logiciel)
    session.commit()
    session.refresh(logiciel)
    return logiciel


def modifier_logiciel(
    session: Session,
    utilisateur: Utilisateur,
    logiciel_id: str,
    nom: str | None = None,
    version: str | None = None,
) -> Logiciel:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)
    logiciel = session.get(Logiciel, logiciel_id)
    if logiciel is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Ce logiciel est introuvable.")
    if nom is not None:
        logiciel.nom = nom.strip()
    if version is not None:
        logiciel.version = version.strip()
    session.commit()
    session.refresh(logiciel)
    return logiciel


def installer_logiciel(
    session: Session,
    utilisateur: Utilisateur,
    equipement_id: str,
    logiciel_id: str,
) -> Equipement:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)
    obtenir_equipement(session, utilisateur, equipement_id)
    if session.get(Logiciel, logiciel_id) is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Ce logiciel est introuvable.")
    deja = session.get(EquipementLogiciel, (equipement_id, logiciel_id))
    if deja is None:
        session.add(EquipementLogiciel(equipement_id=equipement_id, logiciel_id=logiciel_id))
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
    return obtenir_equipement(session, utilisateur, equipement_id)


def lister_services(
    session: Session,
    utilisateur: Utilisateur,
    etat: str | None = None,
    texte: str | None = None,
) -> list[Service]:
    _charger_utilisateur(session, utilisateur)
    requete = select(Service).order_by(Service.id)
    if etat:
        requete = requete.where(Service.etat == _etat(etat))
    if texte:
        requete = requete.where(Service.nom.ilike(f"%{texte.strip()}%"))
    return list(session.scalars(requete))


def obtenir_service(session: Session, utilisateur: Utilisateur, service_id: str) -> Service:
    _charger_utilisateur(session, utilisateur)
    service = session.get(Service, service_id)
    if service is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Le service indiqué est introuvable.")
    return service


def modifier_service(
    session: Session,
    utilisateur: Utilisateur,
    service_id: str,
    nom: str | None = None,
    critique: bool | None = None,
    etat: EtatService | str | None = None,
) -> Service:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)
    service = obtenir_service(session, utilisateur, service_id)
    if nom is not None:
        if not nom.strip():
            raise ErreurMetier("DONNEES_INVALIDES", "Le nom est obligatoire.")
        service.nom = nom.strip()
    if critique is not None:
        service.critique = critique
    if etat is not None:
        service.etat = _etat(etat)
    session.commit()
    session.refresh(service)
    return service
