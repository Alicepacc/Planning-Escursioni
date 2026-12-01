"""Percorsi proposti dai libretti (ADR 0017): mete nelle voci, difficoltà, punteggio."""

from cordata_ingest.activities.proposed import (
    difficulty_match,
    entries_in,
    is_road_pass,
    norm,
    proposed_score,
)

NAMES = {
    norm(n): {"name": n, "kind": k, "lon": 11.5, "lat": 46.2, "ele": e}
    for n, k, e in (
        ("Cima d'Asta", "cima", 2847),
        ("Passo Val Cion", "sella", 1600),
        ("Monte Pelmo", "cima", 3168),
        ("Passo Staulanza", "sella", 1766),
        ("Forcella Ceremana", "sella", 2010),
    )
}

LIBRETTO = """CALENDARIO GITE 2025
Dom 14 settembre
Cima d'Asta (2.847 m) da Passo Val Cion
Disl. 1100 m – Diff. EE
Referente: [nome rimosso]
Dom 21 settembre
Gita in MTB sul Lagorai, Forcella Ceremana
Sab 4 ottobre
Giro del Pelmo da Passo Staulanza, disl. 500 – E
"""


def test_mete_nelle_voci_del_libretto():
    found = entries_in(LIBRETTO, NAMES)
    # «Giro del Pelmo» non nomina «Monte Pelmo»: niente meta per quella voce
    assert [e["meta"] for e in found] == [norm("Cima d'Asta")]
    asta = found[0]
    assert asta["salita"] == 1100 and asta["difficolta"] == "EE" and asta["quota"] == 2847
    assert asta["da"] == norm("Passo Val Cion")
    # la gita in bici non conta; un passo stradale non è una meta, una forcella sì
    assert all(e["meta"] != norm("Forcella Ceremana") for e in found)
    assert is_road_pass("Passo Valles") and not is_road_pass("Forcella Ceremana")


def test_difficolta_dei_sentieri_rispetto_ai_libretti():
    assert difficulty_match("EE", ["E", "EE"]) == 1.0
    assert difficulty_match("E", ["E", "EE"]) == 0.6
    assert difficulty_match("T", ["EEA"]) == 0.0
    assert difficulty_match(None, ["E"]) == 0.5


def test_punteggio_dei_percorsi_proposti():
    good = proposed_score(0.03, None, 1.0, 5)
    assert good["punteggio"] == 100
    # dislivello lontano dai libretti: sotto 80 anche con tante conferme
    assert proposed_score(0.25, None, 1.0, 5)["punteggio"] < 80
    # una sola proposta pesa meno di tante
    assert proposed_score(0.0, None, 1.0, 1)["punteggio"] < good["punteggio"]
