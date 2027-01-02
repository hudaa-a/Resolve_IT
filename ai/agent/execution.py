"""Un tour d'agent : outils du tour, confirmation, extraction de la réponse."""

import time
from typing import Any

from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware, ToolCallLimitMiddleware
from langchain_core.messages import AIMessage
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command

from ai.agent.diagnostic import DiagnosticMiddleware
from ai.agent.etat import CHAMPS_DIAGNOSTIC, EtatDiagnostic, est_demande_directe
from ai.agent.journal import JournalTour
from ai.agent.memoire import ouvrir_memoire
from ai.agent.modele import creer_modele
from ai.agent.outils import outil_recherche
from ai.client_mcp import outils_mcp
from ai.prompts import prompt_systeme
from ai.rag.recherche import Passage
from ai.schemas import Confirmation, ContexteUtilisateur, ReponseAgent, Source
from core.erreurs import ErreurMetier

LIMITE_APPELS_OUTILS = 16
MSG_MCP = (
    "Le serveur métier ne répond pas. Je peux encore consulter la documentation, "
    "mais je ne peux pas lire ni modifier les tickets pour le moment."
)
MSG_CONFIRMATION = "Merci de confirmer cette opération avant que je l'enregistre."


def _config(conversation_id: str) -> dict:
    return {"configurable": {"thread_id": conversation_id}}


def _middleware(journal: JournalTour, diagnostic: DiagnosticMiddleware) -> list:
    return [
        diagnostic,
        ToolCallLimitMiddleware(run_limit=LIMITE_APPELS_OUTILS, exit_behavior="continue"),
        ToolCallLimitMiddleware(
            tool_name="enregistrer_ticket", run_limit=1, exit_behavior="continue"
        ),
        HumanInTheLoopMiddleware(
            interrupt_on={
                "enregistrer_ticket": {"allowed_decisions": ["approve", "reject"]}
            }
        ),
        journal,
    ]


def _creer_graphe(
    outils,
    saver: AsyncSqliteSaver,
    journal: JournalTour,
    diagnostic: DiagnosticMiddleware,
    consigne: str,
):
    return create_agent(
        diagnostic.modele,
        tools=outils,
        system_prompt=consigne,
        checkpointer=saver,
        middleware=_middleware(journal, diagnostic),
        state_schema=EtatDiagnostic,
    )


def _texte_final(messages: list) -> str:
    for message in reversed(messages):
        if isinstance(message, AIMessage) and not message.tool_calls:
            texte = str(message.text).strip()
            if texte:
                return texte
    return ""


def _messages_du_tour(messages: list) -> list:
    debut = 0
    for index, message in enumerate(messages):
        type_msg = getattr(message, "type", None)
        if type_msg == "human":
            debut = index + 1
        elif isinstance(message, tuple) and message and message[0] == "user":
            debut = index + 1
    return messages[debut:]


def _texte_tour_courant(messages: list) -> str:
    """Texte produit pendant ce tour, y compris s'il accompagne un appel d'outil."""
    for message in reversed(_messages_du_tour(messages)):
        if isinstance(message, AIMessage):
            texte = str(message.text).strip()
            if texte:
                return texte
    return ""


def _sources(passages: list[Passage], message: str = "") -> list[Source]:
    vues: set[tuple[str, str | None]] = set()
    sources: list[Source] = []
    for passage in passages:
        cle = (passage.document_id, passage.etape)
        if cle in vues:
            continue
        vues.add(cle)
        sources.append(
            Source(
                document_id=passage.document_id,
                titre=passage.titre,
                version=passage.version,
                etape=passage.etape,
                extrait=passage.extrait,
            )
        )
    if not sources:
        return []
    cites = {
        source.document_id
        for source in sources
        if source.document_id and source.document_id in (message or "")
    }
    if cites:
        return [source for source in sources if source.document_id in cites]
    principal = sources[0].document_id
    return [source for source in sources if source.document_id == principal]


def _resume_operation(operation: str, parametres: dict) -> str:
    titre = parametres.get("titre")
    numero = parametres.get("numero")
    if operation == "creer":
        cible = parametres.get("equipement_id") or parametres.get("service_id") or "la ressource indiquée"
        libelle = f" « {titre} »" if titre else ""
        return f"Créer le ticket{libelle} pour {cible}."
    if operation == "completer":
        return f"Compléter le ticket {numero}."
    if operation == "cloturer":
        return f"Clôturer le ticket {numero}."
    if operation == "rouvrir":
        return f"Rouvrir le ticket {numero}."
    if operation == "signaler_incident":
        return "Vous ajouter aux personnes touchées par l'incident en cours, sans créer de ticket."
    if operation == "modifier_priorite":
        return f"Modifier la priorité du ticket {numero}."
    if operation == "reaffecter":
        return f"Réaffecter le ticket {numero}."
    return f"Exécuter l'opération « {operation} » sur un ticket."


def _confirmation_depuis_interrupt(interrompu: Any) -> Confirmation:
    valeur = interrompu.value if hasattr(interrompu, "value") else interrompu
    demandes = valeur.get("action_requests") or []
    demande = demandes[0] if demandes else {}
    parametres = dict(demande.get("args") or {})
    operation = str(parametres.get("operation") or demande.get("name") or "enregistrer_ticket")
    return Confirmation(
        id=str(interrompu.id),
        operation=operation,
        resume=_resume_operation(operation, parametres),
        parametres=parametres,
    )


def _interrompus(resultat: dict) -> list:
    return list(resultat.get("__interrupt__") or [])


async def _confirmation_en_attente(graphe, conversation_id: str) -> Confirmation | None:
    snapshot = await graphe.aget_state(_config(conversation_id))
    if not snapshot.interrupts:
        return None
    return _confirmation_depuis_interrupt(snapshot.interrupts[0])


def _reponse(
    resultat: dict,
    journal: JournalTour,
    passages: list[Passage],
    mcp_disponible: bool,
) -> ReponseAgent:
    interrompus = _interrompus(resultat)
    confirmation = _confirmation_depuis_interrupt(interrompus[0]) if interrompus else None
    messages = resultat.get("messages") or []
    if confirmation:
        # Ne jamais réutiliser le texte du tour précédent pendant une confirmation.
        message = _texte_tour_courant(messages) or MSG_CONFIRMATION
    else:
        message = _texte_final(messages)
    if not mcp_disponible:
        message = f"{MSG_MCP}\n\n{message}".strip() if message else MSG_MCP
    if not message:
        message = "Je n'ai pas pu produire de réponse."
    return ReponseAgent(
        message=message,
        sources=_sources(passages, message),
        outils=list(journal.appels),
        confirmation=confirmation,
    )


async def _invoquer(graphe, entree, conversation_id: str) -> dict:
    try:
        return await graphe.ainvoke(entree, _config(conversation_id))
    except ErreurMetier:
        raise
    except Exception as exc:
        raise ErreurMetier("IA_INDISPONIBLE", "L'assistant est indisponible.") from exc


async def _precharger_parc(outils, ctx: ContexteUtilisateur, journal: JournalTour, message: str) -> str:
    if not outils or not message or est_demande_directe(message):
        return ""
    par_nom = {outil.name: outil for outil in outils}
    recherche = par_nom.get("rechercher_actifs_incidents")
    if recherche is None:
        return ""
    blocs = []
    for args in (
        {"objet": "equipement"},
        {"objet": "incident", "etat": "en_cours", "site": ctx.site},
        {"objet": "service"},
    ):
        debut = time.perf_counter()
        try:
            resultat = await recherche.ainvoke(args)
            succes = True
            texte = str(resultat)
        except Exception as exc:
            succes = False
            texte = str(exc)
        journal.noter(
            "rechercher_actifs_incidents",
            args,
            texte,
            succes,
            int((time.perf_counter() - debut) * 1000),
        )
        blocs.append(f"{args} -> {texte[:700]}")
    return "Données du parc et des incidents :\n" + "\n".join(blocs)


async def _avec_outils(
    conversation_id: str,
    ctx: ContexteUtilisateur,
    saver: AsyncSqliteSaver,
    action,
    message: str = "",
) -> ReponseAgent:
    passages: list[Passage] = []
    journal = JournalTour()
    outil_doc = outil_recherche(passages)
    modele = creer_modele()
    try:
        async with outils_mcp(ctx) as outils_metier:
            parc = await _precharger_parc(outils_metier, ctx, journal, message)
            diagnostic = DiagnosticMiddleware(ctx, True, passages, modele, parc)
            graphe = _creer_graphe(
                [*outils_metier, outil_doc],
                saver,
                journal,
                diagnostic,
                prompt_systeme(ctx.nom, ctx.role, ctx.site, True),
            )
            return await action(graphe, journal, passages, True)
    except ErreurMetier as exc:
        if exc.code != "MCP_INDISPONIBLE":
            raise
        diagnostic = DiagnosticMiddleware(ctx, False, passages, modele)
        graphe = _creer_graphe(
            [outil_doc],
            saver,
            journal,
            diagnostic,
            prompt_systeme(ctx.nom, ctx.role, ctx.site, False),
        )
        return await action(graphe, journal, passages, False)


async def _executer_tour(coroutine):
    try:
        return await coroutine
    except ErreurMetier:
        raise
    except Exception as exc:
        raise ErreurMetier("IA_INDISPONIBLE", "L'assistant est indisponible.") from exc


async def lire_etat_diagnostic(conversation_id: str) -> dict:
    async with ouvrir_memoire() as saver:
        enregistrement = await saver.aget_tuple(_config(conversation_id))
        if enregistrement is None:
            return {}
        valeurs = enregistrement.checkpoint.get("channel_values") or {}
        return {champ: valeurs.get(champ) for champ in CHAMPS_DIAGNOSTIC}


async def discuter_tour(
    conversation_id: str, message: str, ctx: ContexteUtilisateur
) -> ReponseAgent:
    return await _executer_tour(_discuter_tour(conversation_id, message, ctx))


async def _discuter_tour(
    conversation_id: str, message: str, ctx: ContexteUtilisateur
) -> ReponseAgent:
    async with ouvrir_memoire() as saver:

        async def action(graphe, journal, passages, mcp_disponible):
            if not mcp_disponible:
                en_attente = await _confirmation_en_attente(graphe, conversation_id)
                if en_attente:
                    return ReponseAgent(message=MSG_MCP, confirmation=en_attente)
            else:
                en_attente = await _confirmation_en_attente(graphe, conversation_id)
                if en_attente:
                    # Un nouveau message vaut refus, puis il est traité normalement.
                    await _invoquer(
                        graphe,
                        Command(resume={"decisions": [{"type": "reject"}]}),
                        conversation_id,
                    )
                    journal.appels.clear()
                    passages.clear()
            resultat = await _invoquer(
                graphe, {"messages": [("user", message)]}, conversation_id
            )
            return _reponse(resultat, journal, passages, mcp_disponible)

        return await _avec_outils(conversation_id, ctx, saver, action, message)


async def confirmer_tour(
    conversation_id: str,
    confirmation_id: str,
    accepte: bool,
    ctx: ContexteUtilisateur,
) -> ReponseAgent:
    return await _executer_tour(
        _confirmer_tour(conversation_id, confirmation_id, accepte, ctx)
    )


async def _confirmer_tour(
    conversation_id: str,
    confirmation_id: str,
    accepte: bool,
    ctx: ContexteUtilisateur,
) -> ReponseAgent:
    async with ouvrir_memoire() as saver:

        async def action(graphe, journal, passages, mcp_disponible):
            en_attente = await _confirmation_en_attente(graphe, conversation_id)
            if en_attente is None:
                raise ErreurMetier(
                    "DONNEES_INVALIDES",
                    "Aucune confirmation n'est en attente pour cette conversation.",
                )
            if en_attente.id != confirmation_id:
                raise ErreurMetier(
                    "DONNEES_INVALIDES",
                    "L'identifiant de confirmation ne correspond pas à l'opération en attente.",
                )
            if not mcp_disponible:
                return ReponseAgent(message=MSG_MCP, confirmation=en_attente)
            decision = "approve" if accepte else "reject"
            resultat = await _invoquer(
                graphe,
                Command(resume={"decisions": [{"type": decision}]}),
                conversation_id,
            )
            return _reponse(resultat, journal, passages, mcp_disponible)

        return await _avec_outils(conversation_id, ctx, saver, action)
