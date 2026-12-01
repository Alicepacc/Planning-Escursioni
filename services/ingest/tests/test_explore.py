"""Indice di Esplora e documenti delle attività: funzioni pure."""

from datetime import date

from cordata_ingest.build.activities import activity_slug, equipment, summary
from cordata_ingest.build.explore import mini_profile, season


def test_stagione_indicativa_dalla_quota():
    assert season(900, "E") == [3, 4, 5, 6, 7, 8, 9, 10, 11]
    assert season(2000, "E") == [6, 7, 8, 9, 10]
    assert season(2600, "EE") == [7, 8, 9]
    assert season(2400, "EAI") == [12, 1, 2, 3]


def test_mini_profilo_equidistante():
    points = [[0, 1000], [500, 1100], [1000, 1200]]
    prof = mini_profile(points, n=5)
    assert len(prof) == 5 and prof[0] == 1000 and prof[-1] == 1200


def test_sintesi_solo_dai_dati():
    act = {
        "tipo_percorso": "anello",
        "distanza_km": 13,
        "salita_m": 840,
        "partenza": {"nome": "Casere"},
        "punti_chiave": [
            {"nome": "Casere", "quota_m": 1580},
            {"nome": "Archbichl", "quota_m": 2414},
            {"nome": "Casere", "quota_m": 1580},
        ],
    }
    text = summary(act, {"distance_km": 12.0, "ascent_m": 800})
    assert text == (
        "Anello di circa 13 km e 840 m di dislivello con partenza da Casere: Archbichl (2414 m)."
    )


def test_attrezzatura_indicativa():
    winter = equipment({"difficolta": "EAI", "data": date(2026, 2, 22)}, 2490)
    assert any("ciaspole" in e for e in winter) and any("antivento" in e for e in winter)
    ferrata = equipment({"difficolta": "EEA", "data": date(2020, 7, 19)}, 2436)
    assert any("ferrata" in e for e in ferrata)
    night = equipment({"difficolta": None, "titolo": "Escursione in notturna"}, 1250)
    assert "frontale" in night


def test_indirizzo_leggibile_e_stabile():
    act = {"data": date(2026, 7, 26), "titolo": "Anello Waldnersee", "sezione": "CAI Bolzano"}
    assert activity_slug("x", act) == "2026-07-26-anello-waldnersee-bolzano"


def test_etichette_dai_nomi_dei_punti_chiave():
    from cordata_ingest.build.explore import tags_from_names

    assert tags_from_names(["Albergo Monte Baldo", "Rifugio Baita Fos-ce"]) == {"rifugio"}
    assert tags_from_names(["Casere", "Waldner See", "Cima Nassere"]) == {"lago", "cima"}


def test_stagione_senza_quota_dal_mese_della_gita():
    from cordata_ingest.build.explore import season

    assert season(None, "E", "2026-07-26") == [6, 7, 8]
    assert season(None, "E", "2026-01-10") == [12, 1, 2]
    assert season(None, None) == list(range(1, 13))


def test_attivita_stagionali():
    from cordata_ingest.build.explore import seasonal_tags

    summer = [6, 7, 8, 9, 10]
    assert seasonal_tags("Ciaspolata al rifugio", "EAI", [12, 1, 2, 3], None) == {"ciaspole"}
    assert "ciaspole" in seasonal_tags("Uscita con le racchette da neve", "E", summer, None)
    # bosco tra 900 e 2300 m per almeno un terzo della traccia, percorribile a ottobre
    assert "foliage" in seasonal_tags("Malga Flavona", "E", summer, (0.5, 0.0), 1800)
    assert "foliage" not in seasonal_tags("Cima alta", "EE", summer, (0.5, 0.0), 3000)
    assert "ciaspole" in seasonal_tags("Gruppo Sci e Ciaspe", "E", summer, (0.5, 0.0), 1800)
    assert "foliage" not in seasonal_tags("Malga Flavona", "E", [7, 8, 9], (0.5, 0.0))
    assert "foliage" in seasonal_tags("Tra i larici della Val di Fumo", "E", [7, 8, 9], None)
    # prati d'alta quota a giugno o luglio
    assert "fioriture" in seasonal_tags("Alpe di Siusi", "T", summer, (0.0, 0.4))
    assert "fioriture" not in seasonal_tags("Cima", "EE", [7, 8, 9], (0.0, 0.05))
