"""Ritorno per le traversate (ADR 0018).

Una traccia che finisce lontano dalla partenza è una traversata: la sezione la fa col pullman o
con due auto, chi va da solo deve tornare alla macchina. Per ognuna si calcolano due ritorni:

- **anello**: dall'arrivo alla partenza per un'altra via, sui sentieri segnati, evitando
  l'andata, le strade trafficate e i sentieri più difficili dell'andata;
- **stessa via**: l'andata ripercorsa all'indietro.

Del ritorno ad anello si controllano i sentieri usati, tratto per tratto: quanto è su sentieri
segnati (catasto CAI e reti escursionistiche OSM), quanto su strade asfaltate o trafficate,
la difficoltà più alta, lo stato dei sentieri nel catasto (non percorribile, percorribile
parzialmente), i tratti poco visibili, quanto ricalca l'andata.
"""

from __future__ import annotations

import itertools
import math
import re
from collections import Counter
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import httpx
import shapely
from shapely.geometry import LineString, Point, mapping
from shapely.ops import unary_union

from ..geo.track import haversine_m

GH_URL = "http://localhost:8989"

GAP_M = 500.0  # arrivo a più di 500 m dalla partenza: traversata
RETRACE_NEAR_M = 40.0  # un punto del ritorno entro 40 m dall'andata la ricalca
OUTBOUND_BUFFER_M = 25.0
OUTBOUND_KEEP_M = 300.0  # vicino a partenza e arrivo il ritorno può usare l'andata

# difficoltà CAI → valore più alto di sac_scale (hike_rating di GraphHopper) ammesso al ritorno
RATING_CAP = {"T": 1, "E": 2, "EE": 3, "EEA": 5}
SAC = {0: "-", 1: "T1", 2: "T2", 3: "T3", 4: "T4", 5: "T5", 6: "T6"}

BUSY_ROADS = {"primary", "secondary", "tertiary", "trunk"}
MINOR_ROADS = {"residential", "unclassified", "living_street", "service", "road"}
PAVED = {"asphalt", "paved", "concrete", "paving_stones", "sett", "cobblestone"}
BAD_VISIBILITY = {"bad", "horrible", "no", "very_bad"}
BAD_STATUS = {"non percorribile", "percorribile parzialmente"}

# priorità del ritorno ad anello: lontano dall'andata, sui sentieri segnati, niente strade
LOOP_PRIORITY = [
    {"if": "in_andata", "multiply_by": "0.1"},
    {
        "if": "road_class == PRIMARY || road_class == SECONDARY || road_class == TRUNK",
        "multiply_by": "0.02",
    },
    {"if": "road_class == TERTIARY", "multiply_by": "0.1"},
    {"if": "road_class == RESIDENTIAL || road_class == UNCLASSIFIED", "multiply_by": "0.5"},
    {"if": "foot_network == MISSING", "multiply_by": "0.5"},
]


# ------------------------------------------------------------------ forma


def _scale(lat0: float) -> tuple[float, float]:
    """Metri per grado (longitudine, latitudine) attorno a `lat0`: basta su pochi chilometri."""
    return 111_320 * math.cos(math.radians(lat0)), 110_540.0


def _to_m(geom: Any, lat0: float) -> Any:
    kx, ky = _scale(lat0)
    return shapely.transform(geom, lambda a: a * [kx, ky])


def _to_deg(geom: Any, lat0: float) -> Any:
    kx, ky = _scale(lat0)
    return shapely.transform(geom, lambda a: a / [kx, ky])


def retrace_share(line: Sequence[Sequence[float]], other: Sequence[Sequence[float]]) -> float:
    """Quota (in lunghezza) di `line` che passa entro RETRACE_NEAR_M da `other`."""
    if len(line) < 2 or len(other) < 2:
        return 0.0
    lat0 = line[0][1]
    kx, ky = _scale(lat0)
    ref = _to_m(LineString([c[:2] for c in other]), lat0)
    near = total = 0.0
    for a, b in itertools.pairwise(line):
        seg = haversine_m(a[:2], b[:2])
        mid = Point((a[0] + b[0]) / 2 * kx, (a[1] + b[1]) / 2 * ky)
        total += seg
        if ref.distance(mid) <= RETRACE_NEAR_M:
            near += seg
    return near / total if total else 0.0


def shape_of(coords: Sequence[Sequence[float]]) -> str:
    """«traversata» se l'arrivo è lontano dalla partenza; altrimenti «andata_ritorno» se la
    seconda metà ricalca la prima, «anello» se no."""
    if len(coords) < 2:
        return ""
    if haversine_m(coords[0][:2], coords[-1][:2]) > GAP_M:
        return "traversata"
    half = len(coords) // 2
    if retrace_share(coords[half:], coords[: half + 1]) >= 0.7:
        return "andata_ritorno"
    return "anello"


# ------------------------------------------------------------------ ritorno ad anello


def outbound_area(coords: Sequence[Sequence[float]]) -> dict[str, Any]:
    """L'andata allargata di 25 m, senza i primi e gli ultimi 300 m: area da evitare."""
    lat0 = coords[0][1]
    line = _to_m(LineString([c[:2] for c in coords]), lat0)
    area = line.buffer(OUTBOUND_BUFFER_M, quad_segs=2).simplify(5)
    ends = unary_union(
        [
            _to_m(Point(coords[0][:2]), lat0).buffer(OUTBOUND_KEEP_M),
            _to_m(Point(coords[-1][:2]), lat0).buffer(OUTBOUND_KEEP_M),
        ]
    )
    area = _to_deg(area.difference(ends), lat0)
    return {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "id": "andata", "properties": {}, "geometry": mapping(area)}
        ],
    }


def route_back(
    end: Sequence[float], start: Sequence[float], area: dict[str, Any] | None, cap: int
) -> dict[str, Any]:
    """Dall'arrivo alla partenza, con il dettaglio di ogni tratto. Senza `area` è la via più
    breve sui sentieri (chiusura di un giro quasi chiuso), con l'area evita l'andata."""
    priority = [r for r in LOOP_PRIORITY if area or "in_andata" not in r["if"]]
    body = {
        "profile": "hike",
        "points": [list(end[:2]), list(start[:2])],
        "points_encoded": False,
        "instructions": False,
        "ch.disable": True,
        "details": ["road_class", "surface", "hike_rating", "osm_way_id", "foot_network"],
        "custom_model": {
            "priority": [*priority, {"if": f"hike_rating > {cap}", "multiply_by": "0.02"}],
            **({"areas": area} if area else {}),
        },
    }
    resp = httpx.post(f"{GH_URL}/route", json=body, timeout=180)
    data = resp.json()
    if resp.status_code != 200 or "paths" not in data:
        return {"ok": False, "error": str(data.get("message", resp.text[:200]))}
    path = data["paths"][0]
    return {
        "ok": True,
        "coords": [[round(c[0], 6), round(c[1], 6)] for c in path["points"]["coordinates"]],
        "details": path["details"],
    }


def surface_km(coords: Sequence[Sequence[float]], details: dict[str, list]) -> dict[str, float]:
    """Chilometri per tipo di fondo e di via, dai dettagli di GraphHopper."""
    seg = [haversine_m(a[:2], b[:2]) for a, b in itertools.pairwise(coords)]

    def per_point(key: str) -> list[Any]:
        out: list[Any] = [None] * len(seg)
        for i, j, v in details.get(key, []):
            for k in range(i, min(j, len(seg))):
                out[k] = v
        return out

    road, surf = per_point("road_class"), per_point("surface")
    rating, net = per_point("hike_rating"), per_point("foot_network")
    km: Counter[str] = Counter()
    for k, length in enumerate(seg):
        r, s = (road[k] or "").lower(), (surf[k] or "").lower()
        km["totale"] += length
        if (net[k] or "missing").lower() != "missing":
            km["segnato"] += length
        if r in BUSY_ROADS:
            km["strada_trafficata"] += length
        if r in BUSY_ROADS or (r in MINOR_ROADS and s in PAVED | {"missing", ""}) or s in PAVED:
            km["asfalto"] += length
        elif r == "track":
            km["sterrata"] += length
        else:
            km["sentiero"] += length
    out = {k: round(v / 1000, 2) for k, v in km.items()}
    out["sac_max"] = max((v for v in rating if v is not None), default=0)
    return out


TRAILS_ON_WAYS_SQL = """
SELECT r.relation_id, r.ref, coalesce(r.name_it, r.name), r.network,
       coalesce(t.cai_scale, r.cai_scale), t.sda, t.issues_status, t.issues_description,
       t.issues_last_update, array_agg(DISTINCT m.way_id)
FROM osm_route_members m
JOIN osm_routes r ON r.relation_id = m.relation_id
LEFT JOIN trails t ON t.relation_id = r.relation_id
WHERE m.way_id = ANY (%s)
GROUP BY 1, 2, 3, 4, 5, 6, 7, 8, 9
"""


def trails_used(conn: Any, ways: dict[int, dict[str, float]]) -> list[dict[str, Any]]:
    """I sentieri segnati percorsi (relazioni OSM delle vie davvero percorse), in ordine, con
    lo stato nel catasto CAI (OSM2CAI). La difficoltà CAI si dà solo per i sentieri locali:
    quella di un'alta via vale per tutto il percorso, non per il tratto fatto."""
    from ..difficulty import normalize_cai

    out = []
    for rel, ref, name, network, scale, sda, status, descr, upd, way_ids in conn.execute(
        TRAILS_ON_WAYS_SQL, (list(ways),)
    ):
        metres = sum(ways[w]["m"] for w in way_ids if w in ways)
        if metres < 150:
            continue
        out.append(
            {
                "relation_id": rel,
                "ref": ref or "",
                "name": name or "",
                "network": network,
                "cai": normalize_cai(scale) if network == "lwn" else None,
                "catasto": sda in (3, 4),
                "stato": status or None,
                **({"stato_note": descr, "stato_data": upd} if status in BAD_STATUS else {}),
                "km": round(metres / 1000, 1),
                "_at": min(ways[w]["at"] for w in way_ids if w in ways),
            }
        )
    out.sort(key=lambda t: t["_at"])
    for t in out:
        t.pop("_at")
    return out


VISIBILITY_SQL = """
WITH route AS (SELECT ST_SetSRID(ST_GeomFromText(%s), 4326) AS g)
SELECT coalesce(sum(ST_Length(ST_Intersection(
           ST_Buffer(route.g::geography, 6)::geometry, tw.geom)::geography)), 0)
FROM route JOIN trail_ways tw ON tw.geom && ST_Expand(route.g, 0.0002)
     AND ST_DWithin(tw.geom::geography, route.g::geography, 6)
WHERE tw.trail_visibility = ANY (%s)
"""


def _wkt(coords: Sequence[Sequence[float]]) -> str:
    return "LINESTRING(" + ",".join(f"{c[0]} {c[1]}" for c in coords) + ")"


def poor_visibility_km(conn: Any, coords: Sequence[Sequence[float]]) -> float:
    row = conn.execute(VISIBILITY_SQL, (_wkt(coords), sorted(BAD_VISIBILITY))).fetchone()
    return round(float(row[0]) / 1000, 2) if row else 0.0


def rating_cap(difficulty: str | None, outbound_sac: int) -> int:
    """Al ritorno non più difficile dell'andata: il più alto fra la difficoltà della locandina e
    i sentieri dell'andata."""
    return max(RATING_CAP.get(difficulty or "", 2), outbound_sac)


SAC_RANK_SQL = """
WITH route AS (SELECT ST_SetSRID(ST_GeomFromText(%s), 4326) AS g)
SELECT coalesce(max(CASE w.sac_scale
    WHEN 'hiking' THEN 1 WHEN 'mountain_hiking' THEN 2 WHEN 'demanding_mountain_hiking' THEN 3
    WHEN 'alpine_hiking' THEN 4 WHEN 'demanding_alpine_hiking' THEN 5
    WHEN 'difficult_alpine_hiking' THEN 6 ELSE 0 END), 0)
FROM route JOIN osm_ways w ON w.geom && ST_Expand(route.g, 0.0002)
     AND ST_DWithin(w.geom::geography, route.g::geography, 5)
WHERE ST_Length(ST_Intersection(
    ST_Buffer(route.g::geography, 5)::geometry, w.geom)::geography) > 100
"""


def sac_along(conn: Any, coords: Sequence[Sequence[float]]) -> int:
    """La sac_scale più alta percorsa per almeno 100 m."""
    row = conn.execute(SAC_RANK_SQL, (_wkt(coords),)).fetchone()
    return int(row[0]) if row else 0


def ways_along(coords: Sequence[Sequence[float]], details: dict[str, list]) -> dict:
    """Per ogni via OSM percorsa: metri e primo punto (dai dettagli di GraphHopper)."""
    out: dict[int, dict[str, float]] = {}
    for i, j, way in details.get("osm_way_id", []):
        entry = out.setdefault(int(way), {"m": 0.0, "at": i})
        for k in range(i, min(j, len(coords) - 1)):
            entry["m"] += haversine_m(coords[k][:2], coords[k + 1][:2])
    return out


FLAGS_SQL = """
SELECT way_id,
       coalesce(tags->>'informal', '') = 'yes',
       highway = 'via_ferrata',
       tags ? 'abandoned' OR tags ? 'disused' OR highway IN ('abandoned', 'disused'),
       coalesce(foot, '') IN ('no', 'private')
       OR (coalesce(access, '') IN ('no', 'private') AND coalesce(foot, '') = '')
FROM osm_ways WHERE way_id = ANY (%s)
"""


def flagged_km(conn: Any, ways: dict[int, dict[str, float]]) -> dict[str, float]:
    """Tratti da evitare in un ritorno: sentieri informali (non ufficiali), vie ferrate,
    sentieri abbandonati, accesso vietato ai pedoni (`access=no` con `foot=yes` è permesso)."""
    km: Counter[str] = Counter()
    for way, informal, ferrata, abandoned, closed in conn.execute(FLAGS_SQL, (list(ways),)):
        for flag, on in (
            ("informale", informal),
            ("ferrata", ferrata),
            ("abbandonato", abandoned),
            ("vietato", closed),
        ):
            if on:
                km[flag] += ways[way]["m"] / 1000
    return {k: round(v, 2) for k, v in km.items()}


# ------------------------------------------------------------------ scelta

MAX_DAY_MIN = 480  # giro intero entro 8 ore di cammino (tempi CAI, soste escluse)
LOOP_MAX_RETRACE = 0.35
LOOP_MIN_MARKED = 0.75
LOOP_MAX_PAVED_KM = 1.5
LOOP_MAX_PAVED_SHARE = 0.2
LOOP_MAX_BUSY_KM = 0.3
LOOP_MAX_POOR_KM = 0.3
LOOP_MAX_INFORMAL_KM = 0.3
LOOP_EXTRA = 1.4  # l'anello può durare fino al 40% in più della stessa via (almeno un'ora)
CLOSE_MAX_KM = 3.0  # chiusura: il tratto che manca a un giro quasi chiuso
# nella chiusura, breve, basta metà su sentieri segnati: il resto è un sentiero o una forestale
# (l'asfalto e gli altri controlli restano)
CLOSE_MIN_MARKED = 0.5
# ed è un pezzo mancante: al massimo metà dell'andata (altrimenti è la stessa via)
CLOSE_MAX_SHARE = 0.5
DECLARED_KM_TOL = 0.15
DECLARED_MIN_TOL = 0.25
DECLARED_UP_TOL = 0.25


def path_problems(
    cand: dict[str, Any],
    cap: int,
    ferrata_ok: bool,
    retrace: bool = True,
    min_marked: float = LOOP_MIN_MARKED,
) -> list:
    """Perché un ritorno sui sentieri non va: lista vuota se va bene."""
    km, flags = cand["km"], cand.get("flags") or {}
    total = max(km.get("totale", 0.0), 0.01)
    out = []
    if retrace and cand["retrace"] > LOOP_MAX_RETRACE:
        out.append(f"ricalca l'andata per il {cand['retrace']:.0%}")
    if km.get("segnato", 0.0) / total < min_marked:
        out.append(f"solo il {km.get('segnato', 0.0) / total:.0%} su sentieri segnati")
    paved = km.get("asfalto", 0.0)
    if paved > LOOP_MAX_PAVED_KM or paved / total > LOOP_MAX_PAVED_SHARE:
        out.append(f"{paved:.1f} km su asfalto".replace(".", ","))
    if km.get("strada_trafficata", 0.0) > LOOP_MAX_BUSY_KM:
        out.append(f"{km['strada_trafficata']:.1f} km su strade trafficate".replace(".", ","))
    if km.get("sac_max", 0) > cap:
        out.append(f"tratti più difficili dell'andata ({SAC[km['sac_max']]})")
    if cand.get("poor_vis_km", 0.0) > LOOP_MAX_POOR_KM:
        out.append(f"{cand['poor_vis_km']:.1f} km di sentiero poco visibile".replace(".", ","))
    if flags.get("informale", 0.0) > LOOP_MAX_INFORMAL_KM:
        out.append(f"{flags['informale']:.1f} km di sentieri non ufficiali".replace(".", ","))
    if flags.get("ferrata", 0.0) > 0 and not ferrata_ok:
        out.append("passa per una via ferrata")
    if flags.get("abbandonato", 0.0) > 0:
        out.append("usa un sentiero abbandonato")
    if flags.get("vietato", 0.0) > 0:
        out.append("passa dove l'accesso a piedi è vietato")
    for t in cand.get("trails") or []:
        if t.get("stato") in BAD_STATUS:
            out.append(f"sentiero {t['ref'] or t['name']} {t['stato']} nel catasto")
    return out


def _minutes(duration: str | None) -> int | None:
    m = re.match(r"^\s*(\d{1,2})[:.,h](\d{0,2})", duration or "")
    return int(m.group(1)) * 60 + int(m.group(2) or 0) if m else None


def matches_declared(total: dict[str, Any], declared: dict[str, Any]) -> bool | None:
    """Il giro intero torna con la locandina? La lunghezza (o, se manca, il tempo) e la salita,
    quando ci sono. None se la locandina non dà nessuno dei tre."""
    checks = []
    km = declared.get("distance_km")
    minutes = _minutes(declared.get("duration"))
    if km:
        checks.append(abs(total["distance_km"] - km) / km <= DECLARED_KM_TOL)
    elif minutes:
        checks.append(abs(total["cai_forward_min"] - minutes) / minutes <= DECLARED_MIN_TOL)
    up = declared.get("ascent_m")
    if up:
        # piccoli dislivelli: il modello del terreno sbaglia di qualche decina di metri
        checks.append(abs(total["ascent_m"] - up) <= max(DECLARED_UP_TOL * up, 150))
    return all(checks) if checks else None


def closed_by_numbers(declared: dict[str, Any], computed: dict[str, Any], line: list) -> bool:
    """La locandina descrive un giro chiuso anche senza dirlo: salita e discesa uguali e
    lunghezza come quella della traccia, che finisce a meno di 2 km dalla partenza."""
    up, down, km = (declared.get(k) for k in ("ascent_m", "descent_m", "distance_km"))
    return bool(
        up
        and down
        and km
        and abs(up - down) <= 0.05 * up
        and abs(computed["distance_km"] - km) <= DECLARED_KM_TOL * km
        and haversine_m(line[0][:2], line[-1][:2]) <= 2000
    )


def _hours(minutes: float) -> str:
    return f"{minutes / 60:.1f}".replace(".", ",") + " ore"


def choose(
    close: dict[str, Any] | None,
    loop: dict[str, Any] | None,
    same: dict[str, Any],
    cap: int,
    ferrata_ok: bool,
    declared: dict[str, Any],
    poster_loop: bool,
) -> dict[str, Any]:
    """Il ritorno: la chiusura di un giro quasi chiuso, se torna con la locandina; poi un anello,
    se i sentieri vanno bene e non è troppo più lungo della stessa via; poi la stessa via, se il
    giro sta in una giornata; altrimenti resta una traversata. Se la locandina descrive un giro,
    l'anello deve tornare anche con i suoi numeri e la stessa via non vale."""
    same_min = same["total"]["cai_forward_min"]
    outbound_km = same["total"]["distance_km"] / 2
    reasons: list[str] = []
    if (
        close
        and close["km"].get("totale", 99) <= CLOSE_MAX_KM
        and close["km"].get("totale", 99) <= CLOSE_MAX_SHARE * outbound_km
        and not path_problems(close, cap, ferrata_ok, retrace=False, min_marked=CLOSE_MIN_MARKED)
        and matches_declared(close["total"], declared)
    ):
        return {"kind": "anello", "chiusura": True, "scartati": []}

    def contradicts(total: dict[str, Any]) -> bool:
        return poster_loop and matches_declared(total, declared) is False

    if loop:
        reasons = path_problems(loop, cap, ferrata_ok)
        loop_min = loop["total"]["cai_forward_min"]
        if loop_min > MAX_DAY_MIN:
            reasons.append(f"anello di {_hours(loop_min)}")
        elif loop_min > max(LOOP_EXTRA * same_min, same_min + 60):
            reasons.append(f"anello di {_hours(loop_min)} contro {_hours(same_min)}")
        if not reasons and contradicts(loop["total"]):
            reasons.append("anello diverso da quello della locandina")
        if not reasons:
            return {"kind": "anello", "chiusura": False, "scartati": []}
    else:
        reasons = ["nessun anello sui sentieri"]
    # un giro della locandina non diventa un andata e ritorno: sarebbe un'altra gita
    if same_min <= MAX_DAY_MIN and not poster_loop:
        return {"kind": "stessa_via", "chiusura": False, "scartati": reasons}
    if poster_loop:
        reasons.append("la locandina descrive un anello che la traccia non chiude")
    else:
        reasons.append(f"stessa via di {_hours(same_min)}")
    return {"kind": None, "chiusura": False, "scartati": reasons}


# ------------------------------------------------------------------ notte in rifugio

LONG_DAY_MIN = 420  # oltre 7 ore di cammino (soste escluse) in giornata è molto lungo
HUT_NEAR_M = 150.0  # il rifugio è sul percorso
HUT_MIN_DAY_MIN = 90  # niente notte a meno di un'ora e mezza dalla partenza o dall'arrivo

HUTS_SQL = """
WITH route AS (SELECT ST_SetSRID(ST_GeomFromText(%s), 4326) AS g)
SELECT coalesce(h.name_it, h.name), h.ele, ST_X(h.geom), ST_Y(h.geom)
FROM route JOIN gazetteer h ON h.geom && ST_Expand(route.g, 0.003)
     AND ST_DWithin(h.geom::geography, route.g::geography, %s)
WHERE h.kind = 'rifugio' AND coalesce(h.name_it, h.name) IS NOT NULL
"""


def overnight(conn: Any, points: Sequence[Sequence[float]]) -> dict[str, Any] | None:
    """Il rifugio sul percorso che divide meglio il giro in due giorni. `points` è il profilo
    [metri, quota, lon, lat, minuti cumulati]; un rifugio può essere toccato due volte (andata e
    ritorno per la stessa via): conta ogni passaggio."""
    if len(points) < 2:
        return None
    total = points[-1][4]
    best = None
    for name, ele, lon, lat in conn.execute(HUTS_SQL, (_wkt([p[2:4] for p in points]), HUT_NEAR_M)):
        dist = [haversine_m((p[2], p[3]), (lon, lat)) for p in points]
        near = [i for i, d in enumerate(dist) if d <= HUT_NEAR_M]
        runs: list[list[int]] = []
        for i in near:
            if runs and i == runs[-1][-1] + 1:
                runs[-1].append(i)
            else:
                runs.append([i])
        for run in runs:
            i = min(run, key=lambda k: dist[k])
            day1, day2 = points[i][4], total - points[i][4]
            if min(day1, day2) < HUT_MIN_DAY_MIN:
                continue
            worst = max(day1, day2)
            if best is None or worst < best["_worst"]:
                best = {
                    "name": name,
                    "ele_m": round(ele) if ele else None,
                    "lon": round(lon, 5),
                    "lat": round(lat, 5),
                    "dist_km": round(points[i][0] / 1000, 2),
                    "giorno1_min": round(day1),
                    "giorno2_min": round(day2),
                    "_worst": worst,
                }
    if best:
        best.pop("_worst")
    return best


def two_day_choice(
    conn: Any,
    line: list,
    loop: dict[str, Any] | None,
    loop_ok: bool,
    allow_same: bool,
    points_of: Any,
) -> dict[str, Any] | None:
    """Se in giornata nessun ritorno va: un giro in due giorni con una notte in rifugio, se c'è
    un rifugio sul percorso e ogni giorno sta in 8 ore. Prima l'anello (se i suoi sentieri vanno
    e non è troppo più lungo della stessa via), poi la stessa via."""
    found: dict[str, dict[str, Any]] = {}
    options = []
    if loop and loop_ok:
        options.append(("anello", line + loop["coords"][1:]))
    if allow_same:
        options.append(("stessa_via", line + line[-2::-1]))
    for kind, coords in options:
        points = points_of(coords)
        hut = overnight(conn, points)
        if hut and max(hut["giorno1_min"], hut["giorno2_min"]) <= MAX_DAY_MIN:
            found[kind] = {"kind": kind, "rifugio": hut, "total_min": points[-1][4]}
    if "anello" in found and "stessa_via" in found:
        same_min = found["stessa_via"]["total_min"]
        if found["anello"]["total_min"] <= max(LOOP_EXTRA * same_min, same_min + 60):
            return found["anello"]
        return found["stessa_via"]
    return found.get("anello") or found.get("stessa_via")


# ------------------------------------------------------------------ documento

CACHE_VERSION = 2


def _cache_key(line: Sequence[Sequence[float]], difficulty: str | None) -> str:
    import hashlib
    import json

    raw = json.dumps([CACHE_VERSION, difficulty, [[round(c[0], 5), round(c[1], 5)] for c in line]])
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def measure(conn: Any, line: Sequence[Sequence[float]], back: dict[str, Any]) -> dict[str, Any]:
    """Un ritorno sui sentieri e i suoi controlli."""
    coords = back["coords"]
    ways = ways_along(coords, back["details"])
    return {
        "coords": coords,
        "km": surface_km(coords, back["details"]),
        "retrace": round(retrace_share(coords, line), 2),
        "trails": trails_used(conn, ways),
        "poor_vis_km": poor_visibility_km(conn, coords),
        "flags": flagged_km(conn, ways),
    }


def candidates(conn: Any, line: Sequence[Sequence[float]], difficulty: str | None) -> dict:
    """Anello e chiusura calcolati con GraphHopper (servono il server e il database)."""
    sac_out = sac_along(conn, line)
    cap = rating_cap(difficulty, sac_out)
    out: dict[str, Any] = {"sac_andata": sac_out, "cap": cap}
    for name, area in (("anello", outbound_area(line)), ("chiusura", None)):
        back = route_back(line[-1], line[0], area, cap)
        out[name] = measure(conn, line, back) if back["ok"] else None
    return out


def cached_candidates(
    conn: Any, doc_id: str, line: Sequence[Sequence[float]], difficulty: str | None, cache: Path
) -> dict[str, Any] | None:
    """Dalla cache se la traccia non è cambiata; altrimenti calcolati e salvati. None se il
    server dei percorsi non risponde."""
    import json

    key = _cache_key(line, difficulty)
    path = cache / f"{doc_id}.json"
    if path.exists():
        saved = json.loads(path.read_text("utf-8"))
        if saved.get("key") == key:
            return saved
    try:
        found = candidates(conn, line, difficulty)
    except httpx.HTTPError:
        return None
    cache.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"key": key, **found}, ensure_ascii=False), "utf-8")
    return {"key": key, **found}


def _public_trails(trails: list[dict[str, Any]], on_ferrata: bool) -> list[dict[str, Any]]:
    keep = ("ref", "name", "network", "cai", "km", "catasto", "stato")
    out = [{k: t.get(k) for k in keep} for t in trails]
    for t in out:
        if t["ref"] == "SI" and not t["name"]:
            t["name"] = "Sentiero Italia CAI"
        # la relazione di una ferrata comprende i sentieri di accesso: si dice se è solo quello
        if "ferrata" in t["name"].lower() and not on_ferrata:
            t["name"] += " (solo il sentiero di accesso)"
    return out


def _summary_km(km: dict[str, Any]) -> dict[str, float]:
    keys = ("totale", "segnato", "sentiero", "sterrata", "asfalto", "strada_trafficata")
    return {k: km.get(k, 0.0) for k in keys}


def add_return(doc: dict[str, Any], conn: Any, dem: Any, cache: Path) -> str | None:
    """ADR 0018: a una traversata si aggiunge il ritorno alla partenza (anello o stessa via) e
    la scheda descrive il giro intero; se in giornata è troppo lungo, in due giorni con una notte
    in un rifugio sul percorso; se nessun ritorno va, resta una traversata con i motivi.
    Restituisce il tipo di ritorno, «traversata» o None (non è una traversata)."""
    from ..geo.profile import compute_profile
    from .documents import (
        DEFAULT_PARAMS,
        computed_payload,
        profile_payload,
        simplified_line,
        trails_along,
    )

    line = doc.get("line") or []
    if len(line) < 2 or doc.get("proposed"):
        return None
    shape = shape_of(line)
    poster_type = doc.get("type") or ""
    if shape != "traversata":
        # senza il tipo nella locandina vale la forma della traccia
        if not poster_type:
            doc["type"] = shape
        return None
    difficulty = (doc.get("difficulty") or {}).get("cai")
    # la locandina descrive un giro: il tipo o il titolo («Giro della Croda da Lago»)
    title = doc.get("source_title") or doc.get("title") or ""
    poster_loop = (
        poster_type == "anello"
        or bool(re.match(r"(?i)(giro|anello)\b", title))
        or closed_by_numbers(doc.get("declared") or {}, doc["computed"], line)
    )
    found = cached_candidates(conn, doc["id"], line, difficulty, cache)
    if found is None:
        return None

    def total(coords: list) -> dict[str, Any]:
        return computed_payload(compute_profile(coords, dem, DEFAULT_PARAMS))

    for name in ("anello", "chiusura"):
        if found.get(name):
            found[name]["total"] = total(line + found[name]["coords"][1:])
    same = {"total": total(line + line[-2::-1])}
    choice = choose(
        found.get("chiusura"),
        found.get("anello"),
        same,
        found["cap"],
        difficulty == "EEA",
        doc.get("declared") or {},
        poster_loop,
    )
    outbound = {
        k: doc["computed"][k]
        for k in ("distance_km", "ascent_m", "descent_m", "max_ele_m", "cai_forward_min")
    }
    end_name = (doc.get("stages") or [{}])[-1].get("name") or ""
    if end_name.isupper():
        end_name = end_name.title()
    info: dict[str, Any] = {
        "kind": choice["kind"],
        "poster_type": poster_type or None,
        "poster_loop": poster_loop,
        "end_name": end_name,
        "gap_m": round(haversine_m(line[0][:2], line[-1][:2])),
        "outbound": outbound,
        "scartati": choice["scartati"],
    }
    two_days = None
    if choice["kind"] is None and not poster_loop:
        loop = found.get("anello")
        two_days = two_day_choice(
            conn,
            line,
            loop,
            bool(loop) and not path_problems(loop, found["cap"], difficulty == "EEA"),
            True,
            lambda coords: profile_payload(compute_profile(coords, dem, DEFAULT_PARAMS))["points"],
        )
        if two_days:
            choice = {"kind": two_days["kind"], "chiusura": False, "scartati": choice["scartati"]}
            info["kind"] = two_days["kind"]
    if choice["kind"] is None:
        # se la locandina dice anello il tipo resta il suo: la scheda avvisa che la traccia
        # non chiude il giro
        doc["type"] = "anello" if poster_loop else "traversata"
        doc["return"] = info
        return "traversata"
    if choice["kind"] == "anello":
        cand = found["chiusura" if choice["chiusura"] else "anello"]
        back = cand["coords"]
        info.update(
            {
                "closing": choice["chiusura"],
                "trails": _public_trails(
                    cand["trails"], (cand.get("flags") or {}).get("ferrata", 0) > 0
                ),
                "km": _summary_km(cand["km"]),
                "sac_max": SAC[cand["km"].get("sac_max", 0)],
            }
        )
    else:
        back = line[-2::-1]
        info["km"] = {"totale": outbound["distance_km"]}
    full = line + back[1:]
    prof = compute_profile(full, dem, DEFAULT_PARAMS)
    info["from_index"] = len(line) - 1
    info["from_m"] = round(prof.distances_m[min(len(line) - 1, len(prof.distances_m) - 1)])
    doc["computed"] = computed_payload(prof)
    doc["profile"] = profile_payload(prof)
    doc["trails"] = trails_along(conn, full)
    doc["type"] = "anello" if choice["kind"] == "anello" else "andata_ritorno"
    # la linea disegnata: andata e ritorno semplificati a parte, per sapere dove comincia il
    # ritorno
    out_line = simplified_line(line)
    back_line = simplified_line(back)
    doc["line"] = out_line + back_line[1:]
    info["from_index"] = len(out_line) - 1
    xs = [c[0] for c in doc["line"]]
    ys = [c[1] for c in doc["line"]]
    doc["bbox"] = [round(min(xs), 5), round(min(ys), 5), round(max(xs), 5), round(max(ys), 5)]
    stages = doc.get("stages") or []
    if stages:
        last = doc["profile"]["points"][-1]
        first = stages[0]
        stages.append(
            {
                "name": first["name"],
                "declared_ele_m": first.get("declared_ele_m"),
                "ele_m": last[1],
                "dist_km": round(last[0] / 1000, 2),
                "cai_min": round(last[4]),
                "offset_m": 0,
                "osm": first.get("osm"),
                "ritorno": True,
            }
        )
    # giro lungo: in giornata è molto lungo, si può dormire in un rifugio sul percorso; se in
    # giornata non sta, il giro è in due giorni
    info["due_giorni"] = bool(two_days)
    info["lungo"] = doc["computed"]["cai_forward_min"] > LONG_DAY_MIN
    if info["lungo"]:
        hut = overnight(conn, doc["profile"]["points"])
        if hut and max(hut["giorno1_min"], hut["giorno2_min"]) <= MAX_DAY_MIN:
            info["rifugio"] = hut
            if two_days and stages:
                night = {
                    "name": hut["name"],
                    "declared_ele_m": None,
                    "ele_m": hut["ele_m"] or 0,
                    "dist_km": hut["dist_km"],
                    "cai_min": hut["giorno1_min"],
                    "offset_m": 0,
                    "notte": True,
                }
                # il rifugio è già una tappa (a meno di 300 m): si segna quella
                same = [st for st in stages if abs(st["dist_km"] - hut["dist_km"]) <= 0.3]
                if same:
                    same[0]["notte"] = True
                else:
                    at = next(
                        (k for k, st in enumerate(stages) if st["dist_km"] > hut["dist_km"]),
                        None,
                    )
                    stages.insert(len(stages) if at is None else at, night)
    km = round(doc["computed"]["distance_km"])
    up = round(doc["computed"]["ascent_m"])
    how = "ad anello" if choice["kind"] == "anello" else "per la stessa via"
    when = (
        f", in due giorni con una notte al {info['rifugio']['name']}"
        if two_days and info.get("rifugio")
        else ""
    )
    doc["summary"] = (
        f"{doc.get('summary') or ''} Con il ritorno {how}{when}, calcolato da Cordata: circa "
        f"{km} km e {up} m di salita in tutto."
    ).strip()
    doc["return"] = info
    return f"{choice['kind']}_due_giorni" if two_days else choice["kind"]
