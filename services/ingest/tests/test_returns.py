"""Ritorno per le traversate (ADR 0018): forma della traccia, controlli dei sentieri, scelta."""

from cordata_ingest.build.returns import (
    choose,
    closed_by_numbers,
    matches_declared,
    path_problems,
    retrace_share,
    shape_of,
)

# una retta verso est di circa 3 km, a 46° di latitudine (0.01° di longitudine ≈ 770 m)
OUT = [[11.0 + i * 0.001, 46.0] for i in range(40)]


def test_forma_della_traccia():
    assert shape_of(OUT) == "traversata"
    assert shape_of(OUT + OUT[-2::-1]) == "andata_ritorno"
    # un quadrato di circa 1,5 km di lato: torna alla partenza per un'altra via
    side = [[11.0 + i * 0.001, 46.0] for i in range(20)]
    side += [[11.019, 46.0 + i * 0.0007] for i in range(1, 20)]
    side += [[11.019 - i * 0.001, 46.0133] for i in range(1, 20)]
    side += [[11.0, 46.0133 - i * 0.0007] for i in range(1, 20)]
    assert shape_of(side) == "anello"
    assert retrace_share(OUT[::-1], OUT) > 0.95


def loop(**over):
    base = {
        "km": {
            "totale": 6.0,
            "segnato": 5.8,
            "asfalto": 0.3,
            "strada_trafficata": 0.0,
            "sac_max": 2,
        },
        "retrace": 0.05,
        "poor_vis_km": 0.0,
        "flags": {},
        "trails": [{"ref": "623", "name": "", "stato": "sconosciuto"}],
        "total": {"distance_km": 10.0, "ascent_m": 800, "cai_forward_min": 270},
    }
    for k, v in over.items():
        if k in base["km"]:
            base["km"][k] = v
        else:
            base[k] = v
    return base


def test_controlli_del_ritorno_ad_anello():
    assert path_problems(loop(), cap=2, ferrata_ok=False) == []
    assert "su asfalto" in path_problems(loop(asfalto=2.0), 2, False)[0]
    assert "segnati" in path_problems(loop(segnato=3.0), 2, False)[0]
    assert "più difficili" in path_problems(loop(sac_max=4), 2, False)[0]
    assert "ricalca" in path_problems(loop(retrace=0.6), 2, False)[0]
    assert path_problems(loop(retrace=0.6), 2, False, retrace=False) == []
    assert "vietato" in path_problems(loop(flags={"vietato": 0.2}), 2, False)[0]
    assert "ferrata" in path_problems(loop(flags={"ferrata": 0.4}), 2, False)[0]
    assert path_problems(loop(flags={"ferrata": 0.4}), 5, True) == []
    bad = loop(trails=[{"ref": "121", "name": "", "stato": "non percorribile"}])
    assert path_problems(bad, 2, False) == ["sentiero 121 non percorribile nel catasto"]


def test_numeri_della_locandina():
    total = {"distance_km": 12.0, "ascent_m": 800, "cai_forward_min": 300}
    assert matches_declared(total, {"distance_km": 12.5, "ascent_m": 820}) is True
    assert matches_declared(total, {"distance_km": 16.0}) is False
    assert matches_declared(total, {"duration": "5:15"}) is True
    assert matches_declared(total, {"ascent_m": 400}) is False
    assert matches_declared(total, {}) is None


SAME = {"total": {"distance_km": 8.0, "ascent_m": 700, "cai_forward_min": 240}}
LONG = {"total": {"distance_km": 30.0, "ascent_m": 1900, "cai_forward_min": 600}}


def test_scelta_del_ritorno():
    # un buon anello non troppo più lungo della stessa via
    assert choose(None, loop(), SAME, 2, False, {}, False)["kind"] == "anello"
    # anello su asfalto: si torna per la stessa via, e si dice perché
    pick = choose(None, loop(asfalto=3.0), SAME, 2, False, {}, False)
    assert pick["kind"] == "stessa_via" and "asfalto" in pick["scartati"][0]
    # anello molto più lungo della stessa via
    slow = loop(total={"distance_km": 18.0, "ascent_m": 1200, "cai_forward_min": 420})
    assert choose(None, slow, SAME, 2, False, {}, False)["kind"] == "stessa_via"
    # niente in una giornata: resta una traversata
    assert choose(None, None, LONG, 2, False, {}, False)["kind"] is None
    # giro quasi chiuso che torna con la locandina: si chiude
    close = loop(km={"totale": 1.5, "segnato": 1.5, "sac_max": 2}, retrace=0.8)
    close["total"] = {"distance_km": 12.2, "ascent_m": 780, "cai_forward_min": 290}
    got = choose(close, loop(), SAME, 2, False, {"distance_km": 12.0}, True)
    assert got == {"kind": "anello", "chiusura": True, "scartati": []}
    # una «chiusura» lunga quanto l'andata è la stessa via
    whole = {**close, "km": {**close["km"], "totale": 3.0}}
    short = {"total": {"distance_km": 6.0, "ascent_m": 700, "cai_forward_min": 240}}
    got = choose(whole, None, short, 2, False, {"distance_km": 12.0}, False)
    assert got["kind"] == "stessa_via"
    # la locandina dice anello di 12 km: un anello di 10 km ma senza conferme non va
    other = loop(total={"distance_km": 20.0, "ascent_m": 1300, "cai_forward_min": 300})
    got = choose(None, other, SAME, 2, False, {"distance_km": 12.0}, True)
    assert got["kind"] is None and "non chiude" in got["scartati"][-1]
    # e un giro della locandina non diventa un andata e ritorno
    assert choose(None, None, SAME, 2, False, {}, True)["kind"] is None


def test_giro_chiuso_dai_numeri_della_locandina():
    line = [[11.0, 46.0], [11.01, 46.0]]  # arrivo a circa 770 m dalla partenza
    computed = {"distance_km": 13.0}
    giro = {"ascent_m": 980, "descent_m": 980, "distance_km": 13.4}
    assert closed_by_numbers(giro, computed, line)
    assert not closed_by_numbers({**giro, "descent_m": 1200}, computed, line)
    assert not closed_by_numbers({**giro, "distance_km": 20}, computed, line)
    far = [[11.0, 46.0], [11.05, 46.0]]
    assert not closed_by_numbers(giro, computed, far)
