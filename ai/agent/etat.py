"""État de diagnostic conservé d'un tour à l'autre."""

from __future__ import annotations

import re
from typing import Any, NotRequired

from langchain.agents import AgentState

from ai.rag.recherche import Passage, rechercher

CHAMPS_DIAGNOSTIC = (
    "equipement",
    "equipement_id",
    "systeme",
    "symptomes",
    "message_erreur",
    "echeance_utilisateur",
    "procedure_id",
    "procedure_titre",
    "procedure_version",
    "etapes",
    "etape_courante",
    "essais",
    "phase",
    "ticket_vise",
    "categorie",
    "priorite",
    "synthese",
    "impact",
    "recherche_vide",
    "mesures_securite",
    "titre",
    "erreur_demandee",
    "erreur_inconnue",
    "reouverture",
)

_ECHEC = re.compile(
    r"(c['’]est fait.{0,40}(ne marche|ne fonctionne|toujours pas))"
    r"|(ne marche toujours pas)"
    r"|(ne fonctionne toujours pas)"
    r"|(toujours pas)"
    r"|(ça ne marche toujours pas)"
    r"|(ca ne marche toujours pas)",
    re.IGNORECASE | re.DOTALL,
)
_SECURITE = re.compile(
    r"hameçonnage|hameconnage|phishing|faux site|page douteuse|"
    r"donné mon mot de passe|donne mon mot de passe|identifiants",
    re.IGNORECASE,
)
_REOUVERTURE = re.compile(
    r"rouvr|relanc|réouvert|reouvert|ancien ticket|INC-\d+",
    re.IGNORECASE,
)
_TICKET_DIRECT = re.compile(
    r"^\s*(crée|cree|créer|creer|ouvre|ouvrir)\s+(un\s+)?ticket",
    re.IGNORECASE,
)
_DEMANDE_TICKET = re.compile(
    r"(crée|cree|créer|creer|ouvre|ouvrir|prépare|prepare|préparer|preparer)"
    r".{0,50}ticket"
    r"|ticket.{0,40}(avec les étapes|avec les etapes)",
    re.IGNORECASE | re.DOTALL,
)
_EVALUER_PRIORITE = re.compile(
    r"(évalu|evalu).{0,40}priorit|priorit.{0,40}(ticket|prépare|prepare)",
    re.IGNORECASE | re.DOTALL,
)
_PROCEDURE_ECHOUEE = re.compile(
    r"("
    r"(suivi|suivie|appliqué|appliquee|appliquée|fait).{0,50}"
    r"(procédure|procedure|étapes|etapes)"
    r".{0,50}(sans succès|sans succes|sans résultat|sans resultat|échec|echec)"
    r"|"
    r"(procédure|procedure|étapes|etapes).{0,40}"
    r"(sans succès|sans succes|sans résultat|sans resultat)"
    r")",
    re.IGNORECASE | re.DOTALL,
)
_PANNE_OU_PROCEDURE = re.compile(
    r"(panne connue|incident déjà|incident deja).{0,80}(procédure|procedure)"
    r"|(procédure|procedure).{0,80}(panne connue|incident)"
    r"|est-ce une panne"
    r"|dois-je suivre une procédure"
    r"|dois-je suivre une procedure",
    re.IGNORECASE | re.DOTALL,
)
_PERSONNES = re.compile(r"(\d+)\s*personnes?", re.IGNORECASE)
_EQ_ID = re.compile(r"\bEQ-\d+\b", re.IGNORECASE)
_LECTURE_TICKET = re.compile(
    r"(où en est|ou en est|statut|montre[- ]moi).{0,20}INC-\d+",
    re.IGNORECASE,
)
_ERREUR = re.compile(
    r"(erreur|error|échec|echec|failed|timeout)\s*[:\-]?\s*([^:?\n]+)",
    re.IGNORECASE,
)
_ECHEANCE = re.compile(
    r"(dans une heure|réunion|reunion|avant \d|échéance|echeance)",
    re.IGNORECASE,
)
_INC = re.compile(r"\bINC-\d+\b", re.IGNORECASE)
_PAN = re.compile(r"\bPAN-\d+\b", re.IGNORECASE)
_VEUT_TICKET_OU_SIGNALEMENT = re.compile(
    r"(ticket|signaler|signale[rz]?|rattache)",
    re.IGNORECASE,
)
_PANNE_DECLAREE = re.compile(
    r"(en panne|panne (de |du |d['’]|a |à )|ne (marche|fonctionne) (plus|pas))",
    re.IGNORECASE,
)
_QUESTION_PANNE = re.compile(
    r"(y a[- ]t[- ]il|est[- ]ce qu|existe[- ]t[- ]il|quelle? est|quel est)",
    re.IGNORECASE,
)
_SERVICES_MESSAGE = (
    ("wifi", ("wi-fi", "wifi", "wlan")),
    ("messagerie", ("messagerie", "mail", "outlook", "courriel")),
    ("vpn", ("vpn",)),
    ("imprimante", ("imprimante", "impression")),
    ("reseau", ("réseau", "reseau")),
)
_ERREUR_INCONNUE = re.compile(
    r"(je ne (sais|connais) pas|aucun(e)? (message|erreur)|"
    r"pas (de message|d['’]erreur)|je n['’]ai (pas )?(vu|le message))",
    re.IGNORECASE,
)
_MDP_VERBE = re.compile(
    r"\b(indiquez(?:-moi)?|donnez(?:-moi)?|communiquez(?:-moi)?|envoyez(?:-moi)?|"
    r"quel est|tapez|saisissez|entrez)\b.{0,50}mot de passe",
    re.IGNORECASE | re.DOTALL,
)
_MDP_CONSIGNE = re.compile(
    r"("
    r"\bne\b|\bjamais\b|\bsans\b"
    r"|uniquement dans"
    r"|fen[eê]tre"
    r"|client vpn"
    r"|ne demande jamais"
    r")",
    re.IGNORECASE | re.DOTALL,
)


class EtatDiagnostic(AgentState):
    equipement: NotRequired[str]
    equipement_id: NotRequired[str]
    systeme: NotRequired[str]
    symptomes: NotRequired[str]
    message_erreur: NotRequired[str]
    echeance_utilisateur: NotRequired[str]
    procedure_id: NotRequired[str]
    procedure_titre: NotRequired[str]
    procedure_version: NotRequired[str]
    etapes: NotRequired[list[dict[str, Any]]]
    etape_courante: NotRequired[int]
    essais: NotRequired[list[str]]
    phase: NotRequired[str]
    ticket_vise: NotRequired[str]
    categorie: NotRequired[str]
    priorite: NotRequired[str]
    synthese: NotRequired[dict[str, Any]]
    impact: NotRequired[int]
    recherche_vide: NotRequired[bool]
    mesures_securite: NotRequired[str]
    titre: NotRequired[str]
    erreur_demandee: NotRequired[bool]
    erreur_inconnue: NotRequired[bool]
    reouverture: NotRequired[bool]


def extraire_etat(state: dict[str, Any] | None) -> dict[str, Any]:
    source = state or {}
    return {champ: source.get(champ) for champ in CHAMPS_DIAGNOSTIC if source.get(champ) is not None}


def dernier_message_utilisateur(messages: list) -> str:
    for message in reversed(messages or []):
        type_msg = getattr(message, "type", None)
        if type_msg == "human":
            return str(getattr(message, "text", "") or getattr(message, "content", "")).strip()
        if isinstance(message, tuple) and message and message[0] == "user":
            return str(message[1]).strip()
    return ""


def est_echec_etape(message: str) -> bool:
    return bool(_ECHEC.search(message or ""))


def est_securite(message: str) -> bool:
    return bool(_SECURITE.search(message or ""))


def est_reouverture(message: str) -> bool:
    return bool(_REOUVERTURE.search(message or ""))


def est_demande_directe(message: str) -> bool:
    texte = message or ""
    return bool(_TICKET_DIRECT.search(texte) or _LECTURE_TICKET.search(texte))


def demande_creation_ticket(message: str) -> bool:
    """Vrai si l'utilisateur demande de créer ou de préparer un ticket."""
    texte = (message or "").strip()
    if not texte or est_question_seule_sur_panne(texte):
        return False
    return bool(_TICKET_DIRECT.search(texte) or _DEMANDE_TICKET.search(texte))


def veut_evaluer_et_preparer(message: str) -> bool:
    """Vrai si l'utilisateur demande d'évaluer la priorité et de préparer le ticket."""
    texte = (message or "").strip()
    if not texte:
        return False
    return bool(_EVALUER_PRIORITE.search(texte) and demande_creation_ticket(texte))


def procedure_declaree_en_echec(message: str) -> bool:
    """Vrai si l'utilisateur déclare avoir suivi une procédure sans succès."""
    return bool(_PROCEDURE_ECHOUEE.search(message or ""))


def demande_panne_ou_procedure(message: str) -> bool:
    """Vrai si l'utilisateur demande si la panne est connue ou s'il faut une procédure."""
    return bool(_PANNE_OU_PROCEDURE.search(message or ""))


def inferer_impact(texte: str) -> int:
    trouve = _PERSONNES.search(texte or "")
    if not trouve:
        return 1
    nombre = int(trouve.group(1))
    if nombre >= 20:
        return 3
    if nombre >= 2:
        return 2
    return 1


def ids_equipements_parc(contexte: str) -> set[str]:
    """Identifiants d'équipements déjà lus dans le préchargement du parc."""
    if not contexte:
        return set()
    debut = contexte.lower().find("'objet': 'equipement'")
    if debut < 0:
        debut = contexte.lower().find('"objet": "equipement"')
    if debut < 0:
        return {trouve.group(0).upper() for trouve in _EQ_ID.finditer(contexte)}
    suite = contexte[debut:]
    fin = suite.lower().find("'objet': 'incident'")
    if fin < 0:
        fin = suite.lower().find('"objet": "incident"')
    bloc = suite if fin < 0 else suite[:fin]
    return {trouve.group(0).upper() for trouve in _EQ_ID.finditer(bloc)}


def service_pour_categorie(categorie: str | None) -> str | None:
    return {
        "vpn": "SRV-VPN",
        "reseau": "SRV-WIFI",
        "messagerie": "SRV-MSG",
        "imprimante": "SRV-IMP",
        "compte": "SRV-CPT",
        "securite": "SRV-CPT",
        "logiciel": "SRV-LOG",
    }.get(categorie or "")


def essais_declares(procedure_id: str | None) -> str:
    if procedure_id:
        return (
            f"L'utilisateur déclare avoir suivi {procedure_id} sans succès."
        )
    return "L'utilisateur déclare avoir suivi la procédure documentée sans succès."


def est_question_seule_sur_panne(message: str) -> bool:
    """Vrai si l'utilisateur interroge sur une panne, sans demander de ticket ni de signalement."""
    texte = (message or "").strip()
    if not texte:
        return False
    if _VEUT_TICKET_OU_SIGNALEMENT.search(texte):
        return False
    if _QUESTION_PANNE.search(texte):
        return True
    return texte.endswith("?") and not _PANNE_DECLAREE.search(texte)


def veut_ouvrir_ou_signaler(message: str) -> bool:
    """Vrai si l'utilisateur veut un ticket ou signale une panne, pas s'il pose seulement une question."""
    texte = (message or "").strip()
    if not texte or est_question_seule_sur_panne(texte):
        return False
    return bool(_VEUT_TICKET_OU_SIGNALEMENT.search(texte) or _PANNE_DECLAREE.search(texte))


def _service_du_texte(texte: str) -> str | None:
    brut = (texte or "").lower()
    for nom, mots in _SERVICES_MESSAGE:
        if any(mot in brut for mot in mots):
            return nom
    return None


def incident_meme_service_et_site(contexte: str, message: str, site: str) -> str | None:
    """Retrouve un incident PAN-… déjà lu, pour le même service et le même site."""
    service = _service_du_texte(message)
    if not service or not contexte:
        return None
    site_brut = (site or "").lower()
    for trouve in _PAN.finditer(contexte):
        debut = max(0, trouve.start() - 220)
        fin = min(len(contexte), trouve.end() + 220)
        fenetre = contexte[debut:fin].lower()
        if "resolu" in fenetre and "en_cours" not in fenetre:
            continue
        if _service_du_texte(fenetre) != service:
            continue
        if site_brut and site_brut not in fenetre:
            continue
        return trouve.group(0).upper()
    return None


def inferer_systeme(texte: str) -> str | None:
    brut = (texte or "").lower()
    if "windows" in brut:
        return "windows"
    if "macos" in brut or "mac os" in brut:
        return "macos"
    if "linux" in brut:
        return "linux"
    return None


def demande_mot_de_passe(message: str) -> bool:
    """Vrai seulement pour une demande de secret dans le chat, pas pour une consigne documentée."""
    texte = message or ""
    for phrase in re.split(r"(?<=[\.\!\?\n])", texte):
        if _MDP_VERBE.search(phrase) and not _MDP_CONSIGNE.search(phrase):
            return True
    return False


def formater_etat(etat: dict[str, Any]) -> str:
    lignes = []
    for champ in (
        "phase",
        "equipement",
        "equipement_id",
        "systeme",
        "symptomes",
        "message_erreur",
        "echeance_utilisateur",
        "procedure_id",
        "procedure_version",
        "etape_courante",
        "ticket_vise",
        "categorie",
        "priorite",
        "erreur_demandee",
        "erreur_inconnue",
        "reouverture",
    ):
        if etat.get(champ) not in (None, "", []):
            lignes.append(f"- {champ} : {etat[champ]}")
    essais = etat.get("essais") or []
    if essais:
        lignes.append("- essais déjà faits : " + " | ".join(essais))
    if etat.get("erreur_demandee") and not etat.get("message_erreur") and not etat.get("erreur_inconnue"):
        lignes.append("- demander maintenant le message d'erreur VPN, une seule fois")
    if etat.get("erreur_inconnue"):
        lignes.append("- l'utilisateur ne connaît pas le message d'erreur : continuer la procédure")
    etapes = etat.get("etapes") or []
    courante = int(etat.get("etape_courante") or 1)
    if etat.get("phase") != "questionnement":
        for etape in etapes:
            if int(etape.get("numero") or 0) == courante:
                lignes.append(f"- étape courante : {etape.get('texte')}")
                break
    if etat.get("recherche_vide"):
        lignes.append("- aucune procédure pertinente dans le corpus")
    if etat.get("mesures_securite"):
        lignes.append(f"- mesures documentées : {etat['mesures_securite']}")
    if etat.get("synthese"):
        lignes.append(f"- synthèse ticket : {etat['synthese']}")
    return "\n".join(lignes)


def _choisir_procedure(passages: list[Passage]) -> Passage | None:
    for passage in passages:
        if passage.numero_etape:
            return passage
    return passages[0] if passages else None


def _question_rag(question: str) -> str:
    brut = (question or "").lower()
    if any(m in brut for m in ("rouvr", "relanc", "réouvert", "reouvert", "ancien ticket")):
        return "règle de réouverture d'un ticket clôturé dans les 7 jours"
    if any(m in brut for m in ("wi-fi", "wifi", "wlan")):
        return "Rétablir la connexion Wi-Fi"
    if "vpn" in brut:
        return "Configurer le VPN connexion client"
    if any(m in brut for m in ("imprimante", "impression", "imprimer")):
        return "Résoudre un incident d'impression"
    if any(
        m in brut
        for m in (
            "hameçonnage",
            "hameconnage",
            "phishing",
            "faux site",
            "page douteuse",
            "lien suspect",
        )
    ):
        return "mot de passe saisi sur une page douteuse hameçonnage"
    return question


def question_rag(question: str) -> str:
    return _question_rag(question)


def _passages_reouverture(systeme: str | None) -> list[Passage]:
    passages = rechercher(
        "règle de réouverture d'un ticket clôturé dans les 7 jours",
        systeme=systeme,
        k=8,
    )
    if not any(p.document_id == "DOC-TICKET-01" for p in passages):
        relance = rechercher(
            "DOC-TICKET-01 réouverture possible dans les 7 jours suivant la clôture",
            systeme=systeme,
            k=8,
        )
        if relance:
            passages = relance
    ticket = [p for p in passages if p.document_id == "DOC-TICKET-01"]
    return ticket or passages


def charger_passages(question: str, systeme: str | None) -> list[Passage]:
    if est_reouverture(question):
        return _passages_reouverture(systeme)
    passages = rechercher(_question_rag(question), systeme=systeme, k=8)
    if not passages:
        passages = rechercher(question, systeme=systeme, k=8)
    principal = _choisir_procedure(passages)
    if principal is None:
        return []
    if principal.numero_etape:
        extra = rechercher(
            f"{principal.titre} {principal.document_id}",
            systeme=systeme,
            k=12,
        )
        vus = {(p.document_id, p.numero_etape, p.etape) for p in passages}
        for passage in extra:
            cle = (passage.document_id, passage.numero_etape, passage.etape)
            if passage.document_id == principal.document_id and cle not in vus:
                passages.append(passage)
                vus.add(cle)
    return passages


def etapes_depuis_passages(passages: list[Passage], document_id: str) -> list[dict[str, Any]]:
    etapes = []
    vus: set[int] = set()
    for passage in passages:
        if passage.document_id != document_id or not passage.numero_etape:
            continue
        if passage.numero_etape in vus:
            continue
        vus.add(passage.numero_etape)
        etapes.append(
            {
                "numero": passage.numero_etape,
                "texte": passage.contenu or passage.extrait,
                "etape": passage.etape,
            }
        )
    etapes.sort(key=lambda item: item["numero"])
    return etapes


def appliquer_message(etat: dict[str, Any], message: str) -> dict[str, Any]:
    maj = dict(etat)
    texte = (message or "").strip()
    if not texte:
        return maj

    if est_securite(texte):
        maj["categorie"] = "securite"
        maj["symptomes"] = texte
        maj["priorite"] = "P2"
        maj["phase"] = "ticket" if maj.get("mesures_securite") else "procedure"
    elif maj.get("categorie") == "securite" and not est_demande_directe(texte):
        maj["phase"] = "ticket" if maj.get("mesures_securite") else "procedure"
    elif est_reouverture(texte):
        maj["phase"] = "ticket"
        maj["reouverture"] = True
        trouve = _INC.search(texte)
        if trouve:
            maj["ticket_vise"] = trouve.group(0).upper()
        maj["symptomes"] = maj.get("symptomes") or texte
    elif not est_demande_directe(texte):
        maj["symptomes"] = maj.get("symptomes") or texte
        if not maj.get("phase"):
            maj["phase"] = "questionnement"

    if _ECHEANCE.search(texte):
        maj["echeance_utilisateur"] = texte if "heure" in texte.lower() or "réunion" in texte.lower() or "reunion" in texte.lower() else maj.get("echeance_utilisateur") or texte

    vpn = "vpn" in f"{maj.get('symptomes') or ''} {texte}".lower()
    erreur_inconnue = bool(_ERREUR_INCONNUE.search(texte))
    if erreur_inconnue and vpn:
        maj["erreur_inconnue"] = True
        maj["erreur_demandee"] = True
        maj["phase"] = "procedure"
    else:
        erreur = _ERREUR.search(texte)
        if erreur:
            maj["message_erreur"] = (erreur.group(2) or texte).strip()
            if maj.get("phase") == "questionnement":
                maj["phase"] = "procedure"

    if (
        vpn
        and not maj.get("reouverture")
        and maj.get("categorie") != "securite"
        and not est_demande_directe(texte)
        and not maj.get("erreur_inconnue")
    ):
        if maj.get("message_erreur"):
            if maj.get("phase") == "questionnement":
                maj["phase"] = "procedure"
        elif not maj.get("erreur_demandee"):
            maj["phase"] = "questionnement"
            maj["erreur_demandee"] = True
        else:
            maj["phase"] = "procedure"

    systeme = inferer_systeme(texte)
    if systeme:
        maj["systeme"] = systeme

    if "imprimante" in texte.lower() or "impression" in texte.lower():
        maj["categorie"] = maj.get("categorie") or "imprimante"
    elif "vpn" in texte.lower():
        maj["categorie"] = maj.get("categorie") or "vpn"

    if demande_panne_ou_procedure(texte) or (
        est_question_seule_sur_panne(texte) and not procedure_declaree_en_echec(texte)
    ):
        # Une question sur une panne connue ou une procédure n'ouvre pas encore de ticket.
        if maj.get("phase") == "ticket" and not maj.get("reouverture"):
            maj["phase"] = "procedure"
        elif maj.get("message_erreur") or maj.get("procedure_id"):
            maj["phase"] = "procedure"

    if veut_evaluer_et_preparer(texte):
        maj["phase"] = "ticket"
        maj["symptomes"] = maj.get("symptomes") or texte
        maj["impact"] = inferer_impact(texte)

    if procedure_declaree_en_echec(texte):
        essais = list(maj.get("essais") or [])
        declaration = essais_declares(maj.get("procedure_id"))
        if declaration not in essais:
            essais.append(declaration)
        maj["essais"] = essais
        if demande_creation_ticket(texte):
            maj["phase"] = "ticket"

    if est_echec_etape(texte) and maj.get("procedure_id"):
        courante = int(maj.get("etape_courante") or 1)
        essais = list(maj.get("essais") or [])
        etapes = maj.get("etapes") or []
        libelle = f"Étape {courante} réalisée, panne toujours présente"
        for etape in etapes:
            if int(etape.get("numero") or 0) == courante:
                libelle = f"Étape {courante} : {etape.get('etape') or etape.get('texte')}"
                break
        if libelle not in essais:
            essais.append(libelle)
        maj["essais"] = essais
        suivante = courante + 1
        numeros = [int(e.get("numero") or 0) for e in etapes]
        if numeros and suivante > max(numeros):
            maj["phase"] = "ticket"
            maj["etape_courante"] = courante
        else:
            maj["etape_courante"] = suivante
            maj["phase"] = "procedure"
    return maj


def appliquer_passages(etat: dict[str, Any], passages: list[Passage]) -> dict[str, Any]:
    maj = dict(etat)
    if not passages:
        if maj.get("ticket_vise") or maj.get("phase") == "ticket":
            return maj
        if maj.get("phase") in {"procedure", "questionnement"} and maj.get("symptomes"):
            maj["recherche_vide"] = True
            if maj.get("categorie") == "securite":
                maj["phase"] = "ticket"
        return maj

    principal = _choisir_procedure(passages)
    if maj.get("reouverture"):
        ticket_doc = next((p for p in passages if p.document_id == "DOC-TICKET-01"), None)
        if ticket_doc is not None:
            principal = ticket_doc
    if principal is None:
        return maj
    maj["recherche_vide"] = False
    maj["procedure_id"] = principal.document_id
    maj["procedure_titre"] = principal.titre
    maj["procedure_version"] = principal.version
    etapes = etapes_depuis_passages(passages, principal.document_id)
    if etapes:
        maj["etapes"] = etapes
        maj.setdefault("etape_courante", etapes[0]["numero"])
        if maj.get("phase") not in {"ticket", "questionnement"}:
            maj["phase"] = "procedure"
        essais = list(maj.get("essais") or [])
        declaration = essais_declares(principal.document_id)
        essais = [
            declaration if "déclare avoir suivi" in item and "sans succès" in item else item
            for item in essais
        ]
        if essais:
            maj["essais"] = essais
    else:
        mesures = " ".join(p.extrait for p in passages if p.document_id == principal.document_id)
        if maj.get("categorie") == "securite":
            maj["mesures_securite"] = mesures[:800]
            if maj.get("phase") != "ticket":
                maj["phase"] = "procedure"
        elif maj.get("phase") not in {"ticket", "questionnement"}:
            maj["phase"] = "procedure"
    return maj


def citation_obligatoire(etat: dict[str, Any]) -> str | None:
    if etat.get("reouverture"):
        if etat.get("procedure_id") == "DOC-TICKET-01" and etat.get("procedure_version"):
            return f"DOC-TICKET-01, version {etat['procedure_version']}"
        return None
    if etat.get("procedure_id") and etat.get("procedure_version"):
        return f"{etat['procedure_id']}, version {etat['procedure_version']}"
    return None
