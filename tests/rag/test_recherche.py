from ai.rag.recherche import rechercher


def test_rechercher_sans_index_renvoie_liste_vide():
    assert rechercher("vpn windows") == []
