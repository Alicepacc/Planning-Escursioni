"""Indice di Esplora (SPEC §5.1): un elenco unico e leggero delle escursioni proposte.

- solo le escursioni delle sezioni CAI estratte dalle locandine (attività e itinerari): i sentieri
  del catasto sono un livello della mappa, non proposte (ADR 0012);
- per ciascuno: metriche per filtri e card (tempo, km, D+, D−, quota massima, difficoltà, tipo),
  partenza, riquadro, **mini-profilo** (24 quote), **etichette** (lago, cima, rifugio, acqua,
  panorama) dai luoghi OSM vicini alla traccia, **stagione indicativa** dalla quota;
- un indice dei **luoghi** (cime, rifugi, laghi, paesi, passi, valli) per la ricerca testuale e
  per «distanza da una località», tutto lato client: nessun geocoder esterno.

Scrive `static/data/esplora/index.json` e `static/data/esplora/luoghi.json`.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

import psycopg

PROFILE_SAMPLES = 24
# etichetta → (tipi di luogo, distanza massima dalla traccia in metri)
TAGS: dict[str, tuple[tuple[str, ...], float]] = {
    "lago": (("lago",), 250.0),
    "cima": (("cima",), 60.0),
    "rifugio": (("rifugio",), 120.0),
    "acqua": (("sorgente", "acqua_potabile"), 80.0),
    "panorama": (("panorama",), 100.0),
}
PLACE_KINDS = {
    "cima": "c",
    "rifugio": "r",
    "bivacco": "b",
    "lago": "l",
    "paese": "p",
    "frazione": "f",
    "sella": "s",
    "passo": "s",
    "valle": "v",
    "ghiacciaio": "g",
}


def season(max_ele: float | None, difficulty: str | None, date: str | None = None) -> list[int]:
    """Mesi consigliati (indicativi) dalla quota massima; le ciaspolate d'inverno. Senza quota
    (attività senza traccia né quota dichiarata) il mese della gita e i due vicini."""
    if difficulty and difficulty.upper().startswith("EAI"):
        return [12, 1, 2, 3]
    if max_ele is None:
        if not date:
            return list(range(1, 13))
        month = int(date[5:7])
        return [(month + k - 1) % 12 + 1 for k in (-1, 0, 1)]
    if max_ele < 1200:
        return [3, 4, 5, 6, 7, 8, 9, 10, 11]
    if max_ele < 1800:
        return [5, 6, 7, 8, 9, 10]
    if max_ele < 2400:
        return [6, 7, 8, 9, 10]
    return [7, 8, 9]


# ADR 0016: attività stagionali. Dai dati (bosco e prati lungo la traccia, quota, mesi
# consigliati) e dalle parole della scheda; approssimate, e dette tali nell'app.
SNOW_WORDS = re.compile(r"ciasp|racchette da neve|schneeschuh", re.IGNORECASE)
FOLIAGE_WORDS = re.compile(r"foliage|colori d.autunno|larici|autunnal", re.IGNORECASE)
FLOWER_WORDS = re.compile(r"fioritur|rododendr|stelle alpine|orchide|genzian", re.IGNORECASE)
FOREST_BAND = (900, 2300)  # quota dei boschi che cambiano colore (latifoglie e larici)
MEADOW_MIN_ELE = 1400  # prati e pascoli d'alta quota
FOLIAGE_SHARE = 0.4
FOLIAGE_MAX_ELE = 2500  # sopra, la traccia passa per lo più sopra il bosco
MEADOW_SHARE = 0.2


def _cover_shares(
    conn: psycopg.Connection, profiles: dict[str, list[list[float]]]
) -> dict[str, tuple[float, float]]:
    """Per ogni traccia: quota dei punti nel bosco tra 900 e 2300 m e nei prati sopra 1400 m
    (coperture OSM nella tabella `copertura`). Vuoto se la tabella non c'è."""
    with conn.cursor() as cur:
        cur.execute("SELECT to_regclass('copertura')")
        if cur.fetchone()[0] is None:
            return {}
        cur.execute(
            "CREATE TEMP TABLE IF NOT EXISTS esplora_punti (id text, ele real, geom geometry)"
        )
        cur.execute("TRUNCATE esplora_punti")
        with cur.copy("COPY esplora_punti (id, ele, geom) FROM STDIN") as copy:
            for item_id, points in profiles.items():
                step = max(1, len(points) // 120)  # basta un campione della traccia
                for p in points[::step]:
                    copy.write_row((item_id, p[1], f"SRID=4326;POINT({p[2]} {p[3]})"))
        cur.execute(
            """SELECT p.id, count(*),
                      count(*) FILTER (WHERE p.ele BETWEEN %s AND %s AND EXISTS (
                          SELECT 1 FROM copertura c
                           WHERE c.kind = 'bosco' AND ST_Intersects(c.geom, p.geom))),
                      count(*) FILTER (WHERE p.ele >= %s AND EXISTS (
                          SELECT 1 FROM copertura c
                           WHERE c.kind = 'prato' AND ST_Intersects(c.geom, p.geom)))
                 FROM esplora_punti p GROUP BY p.id""",
            (*FOREST_BAND, MEADOW_MIN_ELE),
        )
        return {i: (bosco / n, prato / n) for i, n, bosco, prato in cur.fetchall() if n}


def seasonal_tags(
    text: str,
    difficulty: str | None,
    months: list[int],
    cover: tuple[float, float] | None,
    max_ele: float | None = None,
) -> set[str]:
    """Ciaspolate, foliage e fioriture per una scheda."""
    out = set()
    snow = bool(difficulty and difficulty.upper().startswith("EAI")) or bool(
        SNOW_WORDS.search(text)
    )
    if snow:
        out.add("ciaspole")
    forest, meadow = cover or (0.0, 0.0)
    woods = forest >= FOLIAGE_SHARE and (max_ele or 0) <= FOLIAGE_MAX_ELE
    if FOLIAGE_WORDS.search(text) or (not snow and woods and 10 in months):
        out.add("foliage")
    if FLOWER_WORDS.search(text) or (meadow >= MEADOW_SHARE and (6 in months or 7 in months)):
        out.add("fioriture")
    return out


def mini_profile(points: list[list[float]], n: int = PROFILE_SAMPLES) -> list[int]:
    if not points:
        return []
    total = points[-1][0] or 1.0
    out, j = [], 0
    for k in range(n):
        target = total * k / (n - 1)
        while j + 1 < len(points) and points[j + 1][0] <= target:
            j += 1
        out.append(round(points[j][1]))
    return out


def _tags_for(conn: psycopg.Connection, lines: dict[str, list[list[float]]]) -> dict[str, set[str]]:
    """Etichette per ogni elemento: luoghi OSM entro una certa distanza dalla traccia."""
    out: dict[str, set[str]] = {k: set() for k in lines}
    with conn.cursor() as cur:
        cur.execute("CREATE TEMP TABLE IF NOT EXISTS esplora_linee (id text, geom geometry)")
        cur.execute("TRUNCATE esplora_linee")
        with cur.copy("COPY esplora_linee (id, geom) FROM STDIN") as copy:
            for item_id, coords in lines.items():
                if len(coords) < 2:
                    continue
                wkt = "LINESTRING(" + ",".join(f"{c[0]} {c[1]}" for c in coords) + ")"
                copy.write_row((item_id, f"SRID=4326;{wkt}"))
        cur.execute("CREATE INDEX ON esplora_linee USING gist (geom)")
        cur.execute("ANALYZE esplora_linee")
        for tag, (kinds, meters) in TAGS.items():
            deg = meters / 80000  # filtro grossolano in gradi, poi distanza vera in metri
            cur.execute(
                """SELECT DISTINCT l.id FROM esplora_linee l JOIN osm_pois p
                   ON p.kind = ANY(%s) AND ST_DWithin(l.geom, p.geom, %s)
                   WHERE ST_DWithin(l.geom::geography, p.geom::geography, %s)""",
                (list(kinds), deg, meters),
            )
            for (item_id,) in cur.fetchall():
                out[item_id].add(tag)
    return out


NAME_TAGS: dict[str, tuple[str, ...]] = {
    "lago": ("lago", "laghi", "laghetto", "laghetti", "see"),
    "cima": ("cima", "monte", "corno", "punta", "croda", "spitze", "kofel", "dosso", "piz"),
    "rifugio": ("rifugio", "malga", "baita", "hutte", "hütte", "alm"),
    "acqua": ("sorgente", "fontana"),
}


def tags_from_names(names: list[str]) -> set[str]:
    """Etichette dai nomi dei punti chiave, quando la traccia non è verificata: conta la prima
    parola («Rifugio Monte Cavone» è un rifugio, non una cima) o il suffisso tedesco («See»)."""
    out = set()
    for name in names:
        words = name.lower().replace("-", " ").split()
        if not words:
            continue
        for tag, keys in NAME_TAGS.items():
            if words[0] in keys or (tag in {"lago", "rifugio"} and words[-1] in keys):
                out.add(tag)
    return out


def silhouette(line: list[list[float]], max_points: int = 40) -> list[list[float]]:
    """Traccia semplificata per le miniature delle schede (forma del giro, non navigazione)."""
    from shapely.geometry import LineString

    if len(line) < 2:
        return []
    geom = LineString([(p[0], p[1]) for p in line])
    # senza preservare la topologia: le andate e ritorno si sovrappongono a sé stesse e con la
    # topologia preservata non si semplificherebbero mai
    tolerance = 0.0004
    simple = geom.simplify(tolerance, preserve_topology=False)
    for _ in range(25):
        if len(simple.coords) <= max_points:
            break
        tolerance *= 1.6
        simple = geom.simplify(tolerance, preserve_topology=False)
    coords = list(simple.coords)
    if len(coords) > max_points:  # ultima difesa: campionamento regolare
        step = len(coords) / max_points
        coords = [coords[int(i * step)] for i in range(max_points - 1)] + [coords[-1]]
    return [[round(x, 4), round(y, 4)] for x, y in coords]


def _minutes(duration: str | None) -> int | None:
    if not duration:
        return None
    h, m = str(duration).split(":")
    return int(h) * 60 + int(m)


def _start(doc: dict[str, Any]) -> list[float] | None:
    lon, lat = doc["start"].get("lon"), doc["start"].get("lat")
    return None if lon is None else [round(lon, 5), round(lat, 5)]


def _itinerary_items(folder: Path, kind: str) -> list[dict[str, Any]]:
    """Attività e itinerari. Se la traccia non è verificata, solo i valori dichiarati: un
    valore calcolato su una traccia forse sbagliata sarebbe un'informazione falsa."""
    items = []
    if not folder.exists():
        return items
    for path in sorted(folder.glob("*.json")):
        if path.name == "index.json":
            continue
        doc = json.loads(path.read_text(encoding="utf-8"))
        d, c = doc["declared"], doc["computed"]
        act = doc.get("activity") or {}
        organizers = ", ".join(o for o in act.get("organizers", []) if o)
        when = act.get("date")
        src = f"{organizers}, {'/'.join(reversed(when.split('-')))}" if when else organizers
        verification = doc.get("verification") or {}
        # i percorsi proposti (ADR 0017) sono calcolati da Cordata: i loro numeri valgono
        verified = verification.get("status", "auto_ok") in ("auto_ok", "proposta")
        # ADR 0018: con il ritorno aggiunto i numeri sono del giro intero, calcolati; quelli
        # della locandina sono della sola traversata
        trust = verified
        if (doc.get("return") or {}).get("kind"):
            d = {**d, "distance_km": None, "ascent_m": None, "descent_m": None, "duration": None}
            trust = True

        def pick(declared: Any, computed: Any, digits: int = 0, ok: bool = trust) -> Any:
            value = declared if declared is not None else (computed if ok else None)
            return None if value is None else round(float(value), digits or None)

        stage_names = [s["name"] for s in doc.get("stages") or []] or [
            p["name"] for p in doc.get("places") or []
        ]
        stage_eles = [
            s["declared_ele_m"] for s in doc.get("stages") or [] if s.get("declared_ele_m")
        ]
        items.append(
            {
                "id": doc["id"],
                "k": "a" if kind == "attivita" else "i",
                "t": doc["title"],
                "sub": doc.get("group") or "",
                "src": src,
                "date": when,
                "fut": bool(act.get("future")),
                "min": pick(_minutes(d.get("duration")), c["cai_forward_min"]),
                "km": pick(d.get("distance_km"), c["distance_km"], 1),
                "up": pick(d.get("ascent_m"), c["ascent_m"]),
                "dn": pick(d.get("descent_m"), c["descent_m"]),
                "max": pick(d.get("max_ele_m"), c["max_ele_m"]),
                "d": (doc.get("difficulty") or {}).get("cai")
                or ((doc.get("difficulty") or {}).get("raw") or None),
                "ty": doc.get("type") or "traversata",
                # partenza: inizio della traccia o, senza traccia (ADR 0013), il primo punto trovato
                "s": [round(x, 5) for x in doc["line"][0]] if doc["line"] else _start(doc),
                "b": doc["bbox"],
                "p": mini_profile(doc["profile"]["points"]) if trust else [],
                "ln": silhouette(doc["line"]) if doc["line"] else [],
                "ok": verified and not doc.get("proposed"),
                **({"r": doc["reliability"]} if doc.get("reliability") is not None else {}),
                **({"pp": True} if doc.get("proposed") else {}),
                # ADR 0018: giro in due giorni con una notte in rifugio
                **({"gg": 2} if (doc.get("return") or {}).get("due_giorni") else {}),
                **({} if doc["line"] else {"nt": True}),
                # deduplica (§7.5): altre proposte dello stesso itinerario, membri nascosti
                **({"alt": len(doc["proposals"]) - 1} if doc.get("proposals") else {}),
                **({"hide": True} if doc.get("canonical") not in (None, doc["id"]) else {}),
                "_line": doc["line"],
                "_prof": doc["profile"]["points"] if doc["line"] else [],
                "_text": " ".join(
                    [doc["title"], doc.get("source_title") or "", doc.get("summary") or ""]
                ),
                "_names": None if verified else stage_names,
                "_season_ele": d.get("max_ele_m")
                or (max(stage_eles) if stage_eles else None)
                or c["max_ele_m"],
            }
        )
    return items


def build_places(conn: psycopg.Connection) -> list[list[Any]]:
    """[nome, tipo, lon, lat, quota] dei luoghi da cercare, senza doppioni nodo/area."""
    with conn.cursor() as cur:
        cur.execute(
            """SELECT DISTINCT ON (kind_code, lower(name), round(ST_X(geom)::numeric, 2),
                                  round(ST_Y(geom)::numeric, 2))
                      name, kind_code, ST_X(geom), ST_Y(geom), ele
               FROM (SELECT name, CASE kind """
            + " ".join(f"WHEN '{k}' THEN '{v}'" for k, v in PLACE_KINDS.items())
            + """ END AS kind_code, geom, ele FROM gazetteer
                     WHERE kind = ANY(%s) AND name IS NOT NULL) g
               ORDER BY kind_code, lower(name), round(ST_X(geom)::numeric, 2),
                        round(ST_Y(geom)::numeric, 2), ele NULLS LAST""",
            (list(PLACE_KINDS),),
        )
        rows = cur.fetchall()
    return [
        [name, code, round(x, 5), round(y, 5), round(ele) if ele else None]
        for name, code, x, y, ele in rows
    ]


def build_explore(conn: psycopg.Connection, static_dir: Path) -> dict[str, Any]:
    data = static_dir / "data"
    # solo escursioni dalle locandine delle sezioni (ADR 0012): i sentieri del catasto restano
    # sulla mappa, con la loro scheda informativa
    items = _itinerary_items(data / "attivita", "attivita") + _itinerary_items(
        data / "itinerari", "itinerario"
    )
    tags = _tags_for(conn, {it["id"]: it["_line"] for it in items})
    cover = _cover_shares(conn, {it["id"]: it["_prof"] for it in items if it["_prof"]})
    for it in items:
        names = it.pop("_names", None)
        found = tags_from_names(names) if names is not None else tags.get(it["id"], set())
        it["mo"] = season(it.pop("_season_ele", None) or it["max"], it.get("d"), it.get("date"))
        found |= seasonal_tags(
            it.pop("_text"), it.get("d"), it["mo"], cover.get(it["id"]), it.get("max")
        )
        if "ciaspole" in found:
            it["mo"] = [12, 1, 2, 3]
        it["tag"] = sorted(found)
        del it["_line"], it["_prof"]
    out = data / "esplora"
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema": 1,
        "generated_at": time.strftime("%Y-%m-%d"),
        "fields": {
            "k": "a=attività CAI dalle locandine, i=itinerario (fixture dalla locandina)",
            "min": "tempo in minuti (dichiarato o calcolato, senza soste)",
            "mo": "mesi consigliati, indicativi (dalla quota massima)",
            "p": f"mini-profilo: {PROFILE_SAMPLES} quote equidistanti",
            "ln": "forma della traccia per le miniature (al massimo 40 punti, lon/lat)",
            "r": "affidabilità della traccia, 0-100 (ADR 0015): nell'app solo da 80 in su",
            "pp": "percorso proposto dalle mete dei libretti, calcolato da Cordata (ADR 0017)",
            "tag": "luoghi OSM vicini alla traccia; ciaspole, foliage, fioriture (ADR 0016)",
        },
        "items": items,
    }
    (out / "index.json").write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    places = build_places(conn)
    (out / "luoghi.json").write_text(
        json.dumps({"schema": 1, "places": places}, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    return {"elementi": len(items), "luoghi": len(places)}
