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
    demande_mot_de_passe,
    dernier_message_utilisateur,
    est_demande_directe,
    extraire_etat,
    formater_etat,
)
from ai.agent.synthese import parametres_creation, synthetiser_ticket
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
                etat.get("message_erreur") or etat.get("symptomes") or message,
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
        return request.override(system_message=SystemMessage(content=consigne))

    def _apres_modele(self, request, reponse):
        etat = extraire_etat(request.state)
        messages = []
        for message in reponse.result:
            messages.append(self._corriger_message(message, etat))
        reponse.result = messages
        return reponse

    def _corriger_message(self, message, etat: dict[str, Any]):
        if not isinstance(message, AIMessage):
            return message
        if message.tool_calls:
            message = self._enrichir_ecriture(message, etat)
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

    def _enrichir_ecriture(self, message: AIMessage, etat: dict[str, Any]) -> AIMessage:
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
