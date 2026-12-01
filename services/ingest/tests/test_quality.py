"""Controlli delle schede per l'app (ADR 0016): titoli chiari, tappe sulla traccia, partenza."""

from cordata_ingest.build.quality import (
    clear_title,
    is_generic_start,
    names_outside_zone,
    split_stages,
    stages_off_route,
)


def doc(title, stages=(), start="", kind=""):
    return {
        "title": title,
        "stages": [{"name": n, "ele_m": e, "offset_m": o} for n, e, o in stages],
        "start": {"nome": start},
        "type": kind,
    }


ROUTE = [("Casera Palughet", 1254, 8), ("Forcella Palughet", 1520, 1), ("Monte Zervoi", 1826, 72)]


def test_titoli_chiari_restano():
    for t in ("Lago di Tovel e Malga Flavona", "Ferrata Strobel", "Rifugio Puez da Passo Gardena"):
        assert clear_title(doc(t, ROUTE, "Casera Palughet")) == (t, False)


def test_titoli_da_evento_si_ripuliscono():
    assert clear_title(doc("Escursione ad anello del Sass Putia"))[0] == "Anello del Sass Putia"
    assert clear_title(doc("Escursione al Bivacco Bedin"))[0] == "Bivacco Bedin"
    assert clear_title(doc("Rifugio Campogrosso (1464 m)"))[0] == "Rifugio Campogrosso"
    assert clear_title(doc("Escursione ad anello dei 3 bivacchi 11/04/2026"))[0] == (
        "Anello dei 3 bivacchi"
    )
    assert clear_title(doc("Cima Libera Rifugio Biasi AL Bicchiere"))[0] == (
        "Cima Libera Rifugio Biasi al Bicchiere"
    )
    assert clear_title(doc("I BORGHI ABBANDONATI DI PALCODA E TAMAR"))[0] == (
        "I Borghi Abbandonati di Palcoda e Tamar"
    )
    assert clear_title(doc("Lago di Erdemolo (2036 m) e Rifugio Sette Selle (1978 m"))[0] == (
        "Lago di Erdemolo e Rifugio Sette Selle"
    )
    # la preposizione iniziale resta se non c'è un prefisso da evento
    assert clear_title(doc("Alla Scoperta dell'Uomo di Mondeval"))[0] == (
        "Alla Scoperta dell'Uomo di Mondeval"
    )
    assert clear_title(doc("\u200bBECCO di Filadonna\u200b"))[0] == "Becco di Filadonna"
    assert clear_title(doc("Ciaspolata in VAL VENEGIA"))[0] == "Ciaspolata in Val Venegia"
    assert clear_title(doc("Su Anticima Monte PELF mt.2450 (gruppo Schiara)"))[0] == (
        "Anticima Monte Pelf (gruppo Schiara)"
    )
    assert clear_title(doc("Malga Doch, Vanoi (TN)"))[0] == "Malga Doch, Vanoi"
    # la partenza non si aggiunge se ripete il nome
    assert clear_title(doc("Montegal - Valmorel", ROUTE, "Malga Montegal"))[0] == (
        "Montegal - Valmorel"
    )


def test_titoli_vaghi_dal_percorso():
    for vague in (
        "Domenica 15 Marzo 2026",
        "Febbraio 2026",
        "Escursione invernale",
        "Marronata sezionale",
        "Organizza: Posti disponibili: 45",
        "Gruppo Sci e Ciaspe I Neveganti",
        "Sez. di Verona COMMISSIONE ESCURSIONISMO",
        "Ora di partenza",
    ):
        title, changed = clear_title(doc(vague, ROUTE, "Casera Palughet"))
        assert changed and title == "Monte Zervoi da Casera Palughet", vague
    # un nome isolato che è una tappa prende il nome intero della tappa
    assert clear_title(doc("Zervoi", ROUTE, "Casera Palughet"))[0] == "Monte Zervoi"
    assert clear_title(doc("Gita sociale – Zervoi", ROUTE, "Casera Palughet"))[0] == "Monte Zervoi"
    # un nome noto resta, con la partenza
    assert clear_title(doc("San Romedio", ROUTE, "Sanzeno"))[0] == "San Romedio da Sanzeno"
    assert clear_title(doc("Paneveggio", ROUTE, "Ponte"))[0] == "Paneveggio"  # partenza generica
    # anello
    title, _ = clear_title(doc("Escursione estiva", ROUTE, "Casera Palughet", "anello"))
    assert title == "Monte Zervoi da Casera Palughet, ad anello"


def test_tappe_lontane_dalla_traccia():
    stages = [{"name": "A", "offset_m": 10}, {"name": "B", "offset_m": 3000}]
    kept, far = split_stages(stages)
    assert [s["name"] for s in kept] == ["A"] and far == ["B"]
    assert not stages_off_route(stages)  # una sola lontana: si toglie la tappa
    stages.append({"name": "C", "offset_m": 900})
    assert stages_off_route(stages)  # metà o più lontane: la traccia non segue la locandina


def test_partenza_generica():
    assert is_generic_start("Pian") and is_generic_start("Parcheggio") and is_generic_start(None)
    assert not is_generic_start("Passo Gardena") and not is_generic_start("Casera Palughet")


def test_titolo_fuori_zona():
    assert names_outside_zone("I borghi abbandonati di Palcoda e Tamar, Prealpi Friulane")
    assert names_outside_zone("Gita sociale sull'Altopiano di Asiago")
    assert not names_outside_zone("Rifugio Puez da Passo Gardena")
