import asyncio

from ai.schemas import ContexteUtilisateur
from ai.service import confirmer, discuter

CTX = ContexteUtilisateur(
    id="imane",
    nom="Imane",
    role="utilisateur",
    site="Casablanca",
    jeton_mcp="jeton-factice",
)


def test_discuter_reponse_factice():
    reponse = asyncio.run(discuter("c1", "Le VPN ne marche pas", CTX))
    assert reponse.message
    assert reponse.confirmation is None


def test_confirmer_refus():
    reponse = asyncio.run(confirmer("c1", "conf-1", False, CTX))
    assert "refusée" in reponse.message
