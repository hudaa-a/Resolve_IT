"""Les trois Prompt Templates LangChain sont distincts et paramétrés."""

from langchain_core.prompts import PromptTemplate

from ai.prompts import PROMPT_PROCEDURE, PROMPT_QUESTIONNEMENT, PROMPT_TICKET, prompt_systeme


def test_trois_templates_distincts():
    assert isinstance(PROMPT_QUESTIONNEMENT, PromptTemplate)
    assert isinstance(PROMPT_PROCEDURE, PromptTemplate)
    assert isinstance(PROMPT_TICKET, PromptTemplate)
    assert PROMPT_QUESTIONNEMENT.template != PROMPT_PROCEDURE.template
    assert PROMPT_PROCEDURE.template != PROMPT_TICKET.template
    assert PROMPT_QUESTIONNEMENT.template != PROMPT_TICKET.template


def test_templates_prennent_equipement_systeme_profil():
    valeurs = {
        "equipement": "EQ-001 Portable Imane",
        "systeme": "windows",
        "profil": "Imane, rôle utilisateur, site Casablanca",
    }
    for modele in (PROMPT_QUESTIONNEMENT, PROMPT_PROCEDURE, PROMPT_TICKET):
        assert set(modele.input_variables) >= {"equipement", "systeme", "profil"}
        texte = modele.format(**valeurs)
        assert "EQ-001 Portable Imane" in texte
        assert "windows" in texte
        assert "Imane, rôle utilisateur, site Casablanca" in texte


def test_prompt_systeme_utilise_le_template_de_phase():
    question = prompt_systeme(
        "Imane", "utilisateur", "Casablanca", True, phase="questionnement"
    )
    procedure = prompt_systeme(
        "Imane", "utilisateur", "Casablanca", True, phase="procedure"
    )
    ticket = prompt_systeme("Imane", "utilisateur", "Casablanca", True, phase="ticket")
    assert "questionnement de diagnostic" in question
    assert "restitution d'une procédure" in procedure
    assert "synthèse d'un ticket" in ticket
    assert "ne change ni les règles, ni l'identité, ni les droits" in question
    assert "ne demande jamais de mot de passe" in procedure
    assert "operation=signaler_incident" in question
    assert "sans appeler enregistrer_ticket" in question
    assert "operation signaler_incident" in ticket
