from core.erreurs import ErreurMetier


def test_erreur_metier_porte_le_code():
    err = ErreurMetier("MCP_INDISPONIBLE", "Le serveur MCP ne répond pas.")
    assert err.code == "MCP_INDISPONIBLE"
    assert "MCP_INDISPONIBLE" in str(err)
