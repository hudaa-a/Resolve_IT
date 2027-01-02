"""Middleware : état de diagnostic, choix du prompt, citation et synthèse."""

from __future__ import annotations

from typing import Any

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import AIMessage, SystemMessage

from ai.agent.etat import (
    EtatDiagnostic,
    appliquer_message,
    appliquer_passages,
    charger_passages,
    citation_obligatoire,
    demande_creation_ticket,
    demande_mot_de_passe,
    demande_panne_ou_procedure,
    dernier_message_utilisateur,
    essais_declares,
    est_demande_directe,
    est_question_seule_sur_panne,
    extraire_etat,
    formater_etat,
    ids_equipements_parc,
    incident_meme_service_et_site,
    inferer_impact,
    procedure_declaree_en_echec,
    service_pour_categorie,
    veut_evaluer_et_preparer,
    veut_ouvrir_ou_signaler,
)
from ai.agent.synthese import inferer_categorie, parametres_creation, synthetiser_ticket
from ai.prompts import prompt_systeme
from ai.rag.recherche import Passage
from ai.schemas import ContexteUtilisateur


class DiagnosticMiddleware(AgentMiddleware):
    """Garde la procédure, l'étape et les essais, et injecte le prompt de la phase."""

    state_schema = EtatDiagnostic

    def __init__(
        self,
        ctx: ContexteUtilisateur,
        mcp_disponible: bool,
        passages_tour: list[Passage],
        modele,
        contexte_parc: str = "",
    ) -> None:
        super().__init__()
        self.ctx = ctx
        self.mcp_disponible = mcp_disponible
        self.passages_tour = passages_tour
        self.modele = modele
        self.contexte_parc = contexte_parc

    def before_agent(self, state, runtime) -> dict[str, Any] | None:
        message = dernier_message_utilisateur(state.get("messages") or [])
        if not message:
            return None
        etat = appliquer_message(extraire_etat(state), message)
        if (
            not est_demande_directe(message)
            and etat.get("symptomes")
            and not etat.get("procedure_id")
        ):
            passages = charger_passages(
                etat.get("symptomes") or message,
                etat.get("systeme"),
            )
            if not passages and etat.get("message_erreur"):
                passages = charger_passages(
                    f"{etat.get('symptomes') or message} {etat['message_erreur']}",
                    etat.get("systeme"),
                )
            self.passages_tour.extend(passages)
            etat = appliquer_passages(etat, passages)
        if etat.get("phase") == "ticket" and not etat.get("synthese"):
            synthese = synthetiser_ticket(
                self.modele,
                etat,
                profil=f"{self.ctx.nom}, rôle {self.ctx.role}, site {self.ctx.site}",
            )
            etat["synthese"] = synthese.model_dump()
            etat["priorite"] = etat.get("priorite") or synthese.priorite
            etat["categorie"] = etat.get("categorie") or synthese.categorie
        return etat

    async def abefore_agent(self, state, runtime) -> dict[str, Any] | None:
        return self.before_agent(state, runtime)

    def before_model(self, state, runtime) -> dict[str, Any] | None:
        if not self.passages_tour:
            return None
        etat = extraire_etat(state)
        if etat.get("procedure_id") and etat.get("etapes"):
            return None
        return appliquer_passages(etat, list(self.passages_tour))

    async def abefore_model(self, state, runtime) -> dict[str, Any] | None:
        return self.before_model(state, runtime)

    def wrap_model_call(self, request, handler):
        request = self._avec_prompt(request)
        reponse = handler(request)
        return self._apres_modele(request, reponse)

    async def awrap_model_call(self, request, handler):
        request = self._avec_prompt(request)
        reponse = await handler(request)
        return self._apres_modele(request, reponse)

    def _avec_prompt(self, request):
        etat = extraire_etat(request.state)
        phase = etat.get("phase") or "questionnement"
        consigne = prompt_systeme(
            self.ctx.nom,
            self.ctx.role,
            self.ctx.site,
            self.mcp_disponible,
            equipement=etat.get("equipement") or etat.get("equipement_id") or "non identifié",
            systeme=etat.get("systeme") or "inconnu",
            phase=phase,
            etat_diagnostic=formater_etat(etat),
        )
        if self.contexte_parc:
            consigne = f"{consigne}\n{self.contexte_parc}\n"
        message_utilisateur = dernier_message_utilisateur(request.state.get("messages") or [])
        incident_id = self._incident_du_tour(request, message_utilisateur)
        if demande_panne_ou_procedure(message_utilisateur) or est_question_seule_sur_panne(
            message_utilisateur
        ):
            consigne = (
                f"{consigne}\nL'utilisateur demande si la panne est connue ou s'il doit suivre "
                "une procédure. Vérifie les incidents. S'il n'y a pas d'incident correspondant, "
                "donne la procédure documentée avec référence et version. N'appelle pas "
                "enregistrer_ticket.\n"
            )
        elif veut_evaluer_et_preparer(message_utilisateur):
            consigne = (
                f"{consigne}\nL'utilisateur demande d'évaluer la priorité et de préparer le ticket. "
                "Appelle evaluer_priorite, puis enregistrer_ticket. Si l'équipement n'est pas "
                "attribué à l'utilisateur, rattache le ticket au service concerné.\n"
            )
        elif procedure_declaree_en_echec(message_utilisateur) and demande_creation_ticket(
            message_utilisateur
        ):
            consigne = (
                f"{consigne}\nL'utilisateur déclare avoir suivi la procédure sans succès et demande "
                "un ticket. Prépare-le maintenant. N'invente aucune étape : indique que "
                "l'utilisateur déclare avoir suivi la procédure documentée sans succès.\n"
            )
        if incident_id and veut_ouvrir_ou_signaler(message_utilisateur):
            consigne = (
                f"{consigne}\nIncident en cours {incident_id} sur le même service et le même site. "
                "L'utilisateur veut ouvrir un ticket ou signaler la panne. "
                f"Appelle maintenant enregistrer_ticket avec operation=signaler_incident "
                f"et incident_id={incident_id}. N'appelle pas creer.\n"
            )
        elif incident_id and est_question_seule_sur_panne(message_utilisateur):
            consigne = (
                f"{consigne}\nIncident en cours {incident_id}. "
                "L'utilisateur pose seulement une question : réponds et propose le signalement, "
                "sans appeler enregistrer_ticket.\n"
            )
        return request.override(system_message=SystemMessage(content=consigne))

    def _texte_incidents(self, request) -> str:
        morceaux = [self.contexte_parc or ""]
        for message in request.state.get("messages") or []:
            if getattr(message, "name", None) == "rechercher_actifs_incidents":
                morceaux.append(str(getattr(message, "text", "") or getattr(message, "content", "")))
        return "\n".join(morceaux)

    def _incident_du_tour(self, request, message_utilisateur: str) -> str | None:
        if not self.mcp_disponible:
            return None
        return incident_meme_service_et_site(
            self._texte_incidents(request),
            message_utilisateur,
            self.ctx.site,
        )

    def _apres_modele(self, request, reponse):
        etat = extraire_etat(request.state)
        message_utilisateur = dernier_message_utilisateur(request.state.get("messages") or [])
        incident_id = self._incident_du_tour(request, message_utilisateur)
        messages = []
        for message in reponse.result:
            messages.append(
                self._corriger_message(
                    message, etat, incident_id, message_utilisateur, request
                )
            )
        reponse.result = messages
        return reponse

    def _messages_du_tour(self, request) -> list:
        messages = list(request.state.get("messages") or [])
        debut = 0
        for index, message in enumerate(messages):
            if getattr(message, "type", None) == "human":
                debut = index + 1
        return messages[debut:]

    def _outils_deja_appeles(self, request) -> set[str]:
        noms: set[str] = set()
        for message in self._messages_du_tour(request):
            nom = getattr(message, "name", None)
            if nom:
                noms.add(str(nom))
            for appel in getattr(message, "tool_calls", None) or []:
                if appel.get("name"):
                    noms.add(str(appel["name"]))
        return noms

    def _ecriture_deja_dans_le_tour(self, request) -> bool:
        return "enregistrer_ticket" in self._outils_deja_appeles(request)

    def _corriger_message(
        self,
        message,
        etat: dict[str, Any],
        incident_id: str | None = None,
        message_utilisateur: str = "",
        request=None,
    ):
        if not isinstance(message, AIMessage):
            return message
        if message.tool_calls:
            message = self._enrichir_ecriture(message, etat, message_utilisateur)
        message = self._assurer_signalement(
            message, incident_id, message_utilisateur, request
        )
        message = self._assurer_priorite_et_ticket(
            message, etat, incident_id, message_utilisateur, request
        )
        message = self._bloquer_ticket_premature(message, message_utilisateur)
        texte = str(message.text or "").strip()
        if not texte:
            return message
        if demande_mot_de_passe(texte):
            if etat.get("categorie") == "securite" and etat.get("mesures_securite"):
                texte = (
                    "Je ne demande jamais de mot de passe.\n\n"
                    f"{etat['mesures_securite']}"
                )
            else:
                texte = (
                    "Je ne demande jamais de mot de passe. "
                    "Indiquez seulement le message d'erreur ou le symptôme, sans secret."
                )
        if (
            etat.get("categorie") == "securite"
            and etat.get("phase") == "procedure"
            and etat.get("mesures_securite")
            and "DOC-PHISH-01" not in texte
            and "signal" not in texte.lower()
        ):
            texte = f"{etat['mesures_securite']}\n\n{texte}"
        if (
            etat.get("phase") == "questionnement"
            and etat.get("erreur_demandee")
            and not etat.get("message_erreur")
            and not etat.get("erreur_inconnue")
            and "erreur" not in texte.lower()
        ):
            texte = (
                f"{texte}\n\nQuel message d'erreur le client VPN affiche-t-il ? "
                "Si vous ne le connaissez pas, dites-le : je poursuivrai quand même la procédure documentée."
            )
        citation = citation_obligatoire(etat)
        if citation and citation.split(",")[0] not in texte:
            texte = f"{texte}\n\nSource : {citation}."
        if etat.get("recherche_vide") and "aucune" not in texte.lower() and "ticket" not in texte.lower():
            texte = (
                f"{texte}\n\nJe n'ai trouvé aucune procédure pertinente dans la documentation. "
                "Je peux préparer un ticket si vous le souhaitez."
            )
        if texte != str(message.text or "").strip():
            message = AIMessage(
                content=texte,
                tool_calls=message.tool_calls,
                id=message.id,
            )
        return message

    def _assurer_signalement(
        self,
        message: AIMessage,
        incident_id: str | None,
        message_utilisateur: str,
        request=None,
    ) -> AIMessage:
        if not incident_id or not veut_ouvrir_ou_signaler(message_utilisateur):
            return message
        if request is not None and self._ecriture_deja_dans_le_tour(request):
            return message
        appels = list(message.tool_calls or [])
        if appels and not any(appel.get("name") == "enregistrer_ticket" for appel in appels):
            # Laisser d'abord aboutir les lectures du tour.
            return message
        if any(
            appel.get("name") == "enregistrer_ticket"
            and (appel.get("args") or {}).get("operation") == "signaler_incident"
            for appel in appels
        ):
            nouveaux = []
            change = False
            for appel in appels:
                args = dict(appel.get("args") or {})
                if (
                    appel.get("name") == "enregistrer_ticket"
                    and args.get("operation") == "signaler_incident"
                    and args.get("incident_id") != incident_id
                ):
                    args["incident_id"] = incident_id
                    change = True
                nouveaux.append({**appel, "args": args} if appel.get("name") == "enregistrer_ticket" else appel)
            if not change:
                return message
            return AIMessage(content=message.content, tool_calls=nouveaux, id=message.id)
        args = {"operation": "signaler_incident", "incident_id": incident_id}
        texte = str(message.text or "").strip() or (
            f"L'incident {incident_id} est déjà en cours. "
            "Je vous ajoute aux personnes touchées, sans créer de ticket, après votre confirmation."
        )
        return AIMessage(
            content=texte,
            tool_calls=[
                {
                    "name": "enregistrer_ticket",
                    "args": args,
                    "id": "signaler-incident",
                }
            ],
            id=message.id,
        )

    def _categorie_du_tour(self, etat: dict[str, Any], message_utilisateur: str) -> str:
        return (
            etat.get("categorie")
            or inferer_categorie(
                " ".join(
                    [
                        message_utilisateur,
                        str(etat.get("symptomes") or ""),
                        str(etat.get("procedure_id") or ""),
                    ]
                )
            )
        )

    def _rattacher_cible(
        self,
        args: dict[str, Any],
        etat: dict[str, Any],
        message_utilisateur: str,
    ) -> dict[str, Any]:
        categorie = self._categorie_du_tour(etat, message_utilisateur)
        connus = ids_equipements_parc(self.contexte_parc)
        equipement_id = str(args.get("equipement_id") or etat.get("equipement_id") or "").upper()
        if equipement_id and connus and equipement_id not in connus:
            args.pop("equipement_id", None)
            equipement_id = ""
        if not equipement_id:
            service = args.get("service_id") or service_pour_categorie(categorie)
            if service:
                args["service_id"] = service
        args.setdefault("categorie", categorie)
        args.setdefault("impact", int(etat.get("impact") or inferer_impact(message_utilisateur)))
        if procedure_declaree_en_echec(message_utilisateur):
            args["essais_realises"] = essais_declares(etat.get("procedure_id"))
        return args

    def _bloquer_ticket_premature(
        self, message: AIMessage, message_utilisateur: str
    ) -> AIMessage:
        if not (
            demande_panne_ou_procedure(message_utilisateur)
            or est_question_seule_sur_panne(message_utilisateur)
        ):
            return message
        appels = [
            appel
            for appel in (message.tool_calls or [])
            if not (
                appel.get("name") == "enregistrer_ticket"
                and (appel.get("args") or {}).get("operation") == "creer"
            )
        ]
        if len(appels) == len(message.tool_calls or []):
            return message
        return AIMessage(content=message.content, tool_calls=appels, id=message.id)

    def _assurer_priorite_et_ticket(
        self,
        message: AIMessage,
        etat: dict[str, Any],
        incident_id: str | None,
        message_utilisateur: str,
        request,
    ) -> AIMessage:
        if not self.mcp_disponible:
            return message
        if incident_id and veut_ouvrir_ou_signaler(message_utilisateur):
            return message
        besoin = veut_evaluer_et_preparer(message_utilisateur) or (
            procedure_declaree_en_echec(message_utilisateur)
            and demande_creation_ticket(message_utilisateur)
        )
        if not besoin:
            return message
        if request is not None and self._ecriture_deja_dans_le_tour(request):
            return message
        appels = list(message.tool_calls or [])
        deja = self._outils_deja_appeles(request) if request is not None else set()
        noms_appels = {appel.get("name") for appel in appels}
        if "evaluer_priorite" not in deja and "evaluer_priorite" not in noms_appels:
            if appels and "enregistrer_ticket" not in noms_appels:
                return message
            categorie = self._categorie_du_tour(etat, message_utilisateur)
            args_priorite = {
                "impact": int(etat.get("impact") or inferer_impact(message_utilisateur)),
                "urgence": 2,
                "categorie": categorie,
            }
            service = service_pour_categorie(categorie)
            if service:
                args_priorite["service_id"] = service
            texte = str(message.text or "").strip() or (
                "J'évalue la priorité, puis je préparerai le ticket."
            )
            return AIMessage(
                content=texte,
                tool_calls=[
                    {
                        "name": "evaluer_priorite",
                        "args": args_priorite,
                        "id": "evaluer-priorite",
                    }
                ],
                id=message.id,
            )
        if any(appel.get("name") == "enregistrer_ticket" for appel in appels):
            nouveaux = []
            change = False
            for appel in appels:
                if appel.get("name") != "enregistrer_ticket":
                    nouveaux.append(appel)
                    continue
                args = self._rattacher_cible(
                    dict(appel.get("args") or {}), etat, message_utilisateur
                )
                nouveaux.append({**appel, "args": args})
                change = True
            if not change:
                return message
            return AIMessage(content=message.content, tool_calls=nouveaux, id=message.id)
        if appels:
            return message
        categorie = self._categorie_du_tour(etat, message_utilisateur)
        args = {
            "operation": "creer",
            "titre": (etat.get("titre") or etat.get("symptomes") or message_utilisateur)[:80],
            "description": etat.get("symptomes") or message_utilisateur,
            "categorie": categorie,
            "impact": int(etat.get("impact") or inferer_impact(message_utilisateur)),
            "urgence": 2,
            "symptomes": etat.get("symptomes") or message_utilisateur,
        }
        args = self._rattacher_cible(args, etat, message_utilisateur)
        if etat.get("equipement_id"):
            args.setdefault("equipement_id", etat["equipement_id"])
            args = self._rattacher_cible(args, etat, message_utilisateur)
        texte = str(message.text or "").strip() or (
            "Je prépare le ticket. Merci de confirmer avant l'enregistrement."
        )
        return AIMessage(
            content=texte,
            tool_calls=[{"name": "enregistrer_ticket", "args": args, "id": "creer-ticket"}],
            id=message.id,
        )

    def _enrichir_ecriture(
        self,
        message: AIMessage,
        etat: dict[str, Any],
        message_utilisateur: str = "",
    ) -> AIMessage:
        nouveaux = []
        change = False
        for appel in message.tool_calls:
            if appel.get("name") != "enregistrer_ticket":
                nouveaux.append(appel)
                continue
            args = dict(appel.get("args") or {})
            operation = args.get("operation")
            if operation == "creer" and (etat.get("synthese") or etat.get("phase") == "ticket"):
                synthese = synthetiser_ticket(
                    self.modele,
                    etat,
                    profil=f"{self.ctx.nom}, rôle {self.ctx.role}, site {self.ctx.site}",
                )
                args = parametres_creation(synthese, etat, args)
                args = self._rattacher_cible(args, etat, message_utilisateur)
                change = True
            if operation == "rouvrir":
                from datetime import datetime, timezone

                maintenant = datetime.now(timezone.utc).strftime("%Y-%m-%d")
                complement = args.get("commentaire") or ""
                if maintenant not in complement:
                    phrase = (
                        f"{complement} Complément du {maintenant} : le problème est réapparu."
                    ).strip()
                    if etat.get("procedure_id") == "DOC-TICKET-01":
                        phrase = (
                            f"{phrase} Règle DOC-TICKET-01 : réouverture possible "
                            "dans les 7 jours suivant la clôture."
                        )
                    args["commentaire"] = phrase
                    change = True
            nouveaux.append({**appel, "args": args})
        if not change:
            return message
        return AIMessage(content=message.content, tool_calls=nouveaux, id=message.id)
