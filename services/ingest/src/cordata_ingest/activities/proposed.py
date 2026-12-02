"""Percorsi proposti dai libretti annuali delle sezioni (ADR 0017).

Una voce di libretto è una riga: data, meta, a volte dislivello, difficoltà, partenza. Troppo
poco per ricostruire la traccia della gita, abbastanza per sapere **dove** le sezioni vanno.
Qui:

1. **Mete**: nei libretti si cercano, vicino a una data, i nomi dei luoghi della zona che
   possono essere una meta (cime, rifugi, bivacchi, laghi, forcelle, ghiacciai), presi dalla
   carta; nomi ambigui (più luoghi lontani con lo stesso nome) o troppo generici («Il Passo»)
   non contano. Nella riga si leggono dislivello, difficoltà e partenza («da Passo Staulanza»).
2. **Una meta, una proposta**: le voci con la stessa meta si uniscono; più libretti e più anni
   la confermano.
3. **Percorso**: dalla partenza detta nei libretti o, se non c'è, dai parcheggi e dai passi
   stradali intorno alla meta, si calcola il percorso sui sentieri fino alla meta e si sceglie
   quello col dislivello più vicino a quello dei libretti. Andata e ritorno per la stessa via.
4. **Punteggio 0–100**: dislivello, quota della meta (se il libretto la dà), difficoltà dei
   sentieri percorsi rispetto a quella dei libretti, numero di conferme. Si pubblica da 80,
   come «percorso proposto»: la scheda dice che è costruito da Cordata, non la traccia della gita.
"""

from __future__ import annotations

import json
import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from ..config import data_dir
from ..geo.area import contains

DEST_KINDS = ("cima", "lago", "sella", "rifugio", "bivacco", "ghiacciaio", "amenity:shelter")
# la meta: prima una cima, poi un rifugio, poi un lago; un passo stradale non è una meta
RANK = {
    "cima": 0,
    "rifugio": 1,
    "bivacco": 1,
    "amenity:shelter": 2,
    "lago": 2,
    "ghiacciaio": 2,
    "sella": 3,
}
ARTICLES = {"il", "la", "lo", "le", "i", "gli", "l"}
DATE = re.compile(
    r"(?i)\b(?:lun|mar|mer|gio|ven|sab|dom)\w*\.?\s+\d{1,2}\b"
    r"|\b\d{1,2}\s+(?:gen|feb|mar|apr|mag|giu|lug|ago|set|ott|nov|dic)\w*"
    r"|\b\d{1,2}[./]\d{1,2}(?:[./]\d{2,4})?\b"
)
DPLUS = re.compile(r"(?i)(?:disl\w*\.?|d\+|\+|↑|salita)\s*:?\s*(?:m\.?\s*)?(\d[.\d]{2,4})")
DIFF = re.compile(r"(?<![A-Za-z])(T|E|EE|EEA|EAI)(?![A-Za-z])")
ELE_AFTER = re.compile(r"^\s*[\(,]?\s*(?:m\.?\s*)?(\d\.?\d{3})\s*m?\b")
SKIP = re.compile(
    r"(?i)\bmtb\b|\bbici|ciclo|\bcorso\b|serata|alpinismo|cascate di ghiaccio|scialp|sci alp"
)
WINDOW_LINES = 8
MIN_DPLUS, MAX_DPLUS = 150, 2500


def norm(text: str) -> str:
    t = unicodedata.normalize("NFKD", text.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()


def is_road_pass(name: str) -> bool:
    """«Passo Valles» è una partenza; «Forcella Ceremana» può essere una meta."""
    return norm(name).startswith(("passo ", "pso "))


def destination_names(conn: Any) -> dict[str, dict[str, Any]]:
    """Nomi delle possibili mete nella zona, non ambigui (stesso nome entro 3 km)."""
    rows = conn.execute(
        """select gid, kind, coalesce(name_it, name), name, ST_X(geom), ST_Y(geom), ele
             from gazetteer where kind = any(%s) and name is not null""",
        (list(DEST_KINDS),),
    ).fetchall()
    found: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for gid, kind, name_it, name, lon, lat, ele in rows:
        if not contains(lon, lat):
            continue
        for variant in {name_it, name}:
            key = norm(variant or "")
            words = key.split()
            if len(words) < 2 or len(key) < 8 or (len(words) == 2 and words[0] in ARTICLES):
                continue
            found[key].append(
                {
                    "gid": gid,
                    "kind": kind,
                    "name": name_it or name,
                    "lon": lon,
                    "lat": lat,
                    "ele": ele,
                }
            )
    out = {}
    for key, places in found.items():
        lons = [p["lon"] for p in places]
        lats = [p["lat"] for p in places]
        if max(max(lons) - min(lons), max(lats) - min(lats)) * 111 < 3:
            out[key] = places[0]
    return out


def _windows(text: str) -> list[str]:
    """Il testo di ogni voce: la riga con la data e le seguenti, fino alla data successiva."""
    lines = [line for line in text.splitlines() if line.strip()]
    out = []
    for i, line in enumerate(lines):
        if not DATE.search(line):
            continue
        window = [line]
        for nxt in lines[i + 1 : i + WINDOW_LINES]:
            if DATE.search(nxt):
                break
            window.append(nxt)
        out.append(" ".join(window))
    return out


def entries_in(text: str, names: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Voci di un libretto con una meta della zona."""
    first: dict[str, list[str]] = defaultdict(list)
    for key in names:
        first[key.split()[0]].append(key)
    for keys in first.values():
        keys.sort(key=len, reverse=True)
    out = []
    for window in _windows(text):
        if SKIP.search(window):
            continue
        tokens = norm(window).split()
        hits: list[tuple[int, str]] = []
        for a, tok in enumerate(tokens):
            for key in first.get(tok, []):
                if tokens[a : a + len(key.split())] == key.split():
                    hits.append((a, key))
                    break
        dests = [h for h in hits if not is_road_pass(names[h[1]]["name"])]
        if not dests:
            continue
        dests.sort(key=lambda h: (RANK.get(names[h[1]]["kind"], 3), h[0]))
        dest = dests[0][1]
        start = next(
            (
                k
                for a, k in hits
                if k != dest and a > 0 and tokens[a - 1] in {"da", "dal", "dalla", "dai"}
            ),
            None,
        )
        dp = DPLUS.search(window)
        dplus = int(re.sub(r"\D", "", dp.group(1))) if dp else None
        if dplus is not None and not MIN_DPLUS <= dplus <= MAX_DPLUS:
            dplus = None
        diff = DIFF.findall(window)
        # quota della meta scritta accanto al nome: «Cima d'Asta (2.847 m)»
        ele = None
        m = re.search(re.escape(names[dest]["name"]), window, re.IGNORECASE)
        if m:
            em = ELE_AFTER.match(window[m.end() : m.end() + 16])
            if em:
                value = int(em.group(1).replace(".", ""))
                ele = value if 300 <= value <= 4000 else None
        out.append(
            {
                "meta": dest,
                "da": start,
                "salita": dplus,
                "difficolta": diff[0] if diff else None,
                "quota": ele,
            }
        )
    return out


def collect(conn: Any) -> tuple[dict[str, list[dict[str, Any]]], dict[str, dict[str, Any]]]:
    """Voci di tutti i libretti già elaborati, raggruppate per meta."""
    names = destination_names(conn)
    records = data_dir() / "activities" / "catalogo" / "record"
    texts = data_dir() / "activities" / "text"
    by_dest: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for path in sorted(records.glob("*.json")):
        if "--" in path.name:
            continue
        rec = json.loads(path.read_text("utf-8"))
        if not str(rec.get("esito", "")).startswith("programma"):
            continue
        text_path = texts / f"{rec['id']}.json"
        if not text_path.exists():
            continue
        text = "\n".join(p["text"] for p in json.loads(text_path.read_text("utf-8"))["pages"])
        for e in entries_in(text, names):
            by_dest[e["meta"]].append(
                {
                    **e,
                    "doc": rec["id"],
                    "sezione": rec.get("sezione"),
                    "url": rec.get("url"),
                    "anno": (rec.get("pubblicato") or "")[:4] or None,
                }
            )
    return by_dest, names


# ---------------------------------------------------------------- percorso

MIN_START_KM, MAX_START_KM = 1.0, 9.0
MAX_CANDIDATES = 10


def trailheads(conn: Any, lon: float, lat: float) -> list[dict[str, Any]]:
    """Partenze possibili: parcheggi (il più vicino per ogni direzione) e passi stradali."""
    rows = conn.execute(
        """
        select 'parcheggio' as kind, null as name, ST_X(geom), ST_Y(geom),
               ST_Distance(geom::geography, p::geography) as d,
               degrees(ST_Azimuth(p, geom)) as az
          from osm_pois, ST_SetSRID(ST_Point(%s, %s), 4326) p
         where kind = 'parcheggio'
           and ST_DWithin(geom::geography, p::geography, %s)
           and not ST_DWithin(geom::geography, p::geography, %s)
        union all
        select 'passo', coalesce(name_it, name), ST_X(geom), ST_Y(geom),
               ST_Distance(geom::geography, p::geography), degrees(ST_Azimuth(p, geom))
          from gazetteer, ST_SetSRID(ST_Point(%s, %s), 4326) p
         where kind = 'sella' and (name ilike 'passo %%' or name_it ilike 'passo %%')
           and ST_DWithin(geom::geography, p::geography, %s)
           and not ST_DWithin(geom::geography, p::geography, %s)
        """,
        (lon, lat, MAX_START_KM * 1000, MIN_START_KM * 1000) * 2,
    ).fetchall()
    best: dict[Any, dict[str, Any]] = {}
    for kind, name, x, y, d, az in rows:
        key = ("passo", name) if kind == "passo" else ("settore", int(((az or 0) + 22.5) // 45) % 8)
        if key not in best or d < best[key]["dist_m"]:
            best[key] = {"kind": kind, "name": name, "lon": x, "lat": y, "dist_m": d}
    return sorted(best.values(), key=lambda s: s["dist_m"])[:MAX_CANDIDATES]


def _ramp(value: float, full: float, zero: float) -> float:
    v = abs(value)
    return 1.0 if v <= full else 0.0 if v >= zero else 1.0 - (v - full) / (zero - full)


CAI_ORDER = ["T", "E", "EE", "EEA"]


def difficulty_match(declared: str | None, trail_scales: list[str]) -> float:
    """1 se la scala più alta dei sentieri percorsi è quella dei libretti, 0,6 se è vicina."""
    if not declared or declared not in CAI_ORDER:
        return 0.5
    scales = [s for s in trail_scales if s in CAI_ORDER]
    if not scales:
        return 0.5
    top = max(CAI_ORDER.index(s) for s in scales)
    gap = abs(top - CAI_ORDER.index(declared))
    return 1.0 if gap == 0 else 0.6 if gap == 1 else 0.0


def proposed_score(
    ascent_dev: float, ele_dev: float | None, diff_match: float, confirmations: int
) -> dict[str, Any]:
    """Punteggio 0–100 di un percorso proposto e le sue parti."""
    parts = {
        "salita": _ramp(ascent_dev, 0.10, 0.30),
        "difficolta": diff_match,
        "conferme": 0.5 if confirmations <= 1 else 0.75 if confirmations == 2 else 1.0,
    }
    weights = {"salita": 0.45, "difficolta": 0.2, "conferme": 0.2}
    if ele_dev is not None:
        parts["quota"] = _ramp(ele_dev, 50, 250)
        weights["quota"] = 0.15
    total = sum(weights.values())
    value = round(100 * sum(parts[k] * w for k, w in weights.items()) / total)
    return {"punteggio": value, "parti": {k: round(v, 2) for k, v in parts.items()}}


def proposals_dir() -> Path:
    return data_dir() / "activities" / "proposte"


MAX_ONE_WAY_KM = 16.0
END_TOLERANCE_M = 150.0
START_TOLERANCE_M = 300.0
# un percorso lungo più di due volte e mezza la linea d'aria gira largo per fare dislivello
MAX_DETOUR = 2.5


def _meters(a: tuple[float, float], b: tuple[float, float]) -> float:
    from math import asin, cos, radians, sin, sqrt

    dlat, dlon = radians(b[1] - a[1]), radians(b[0] - a[0])
    h = sin(dlat / 2) ** 2 + cos(radians(a[1])) * cos(radians(b[1])) * sin(dlon / 2) ** 2
    return 2 * 6371000 * asin(sqrt(h))


def best_route(
    dem: Any, dest: dict[str, Any], starts: list[dict[str, Any]], dplus: float
) -> dict[str, Any] | None:
    """Fra le partenze, il percorso fino alla meta col dislivello più vicino a quello dei
    libretti (solo andata: si torna per la stessa via)."""
    from ..build.documents import DEFAULT_PARAMS, computed_payload
    from ..geo.profile import compute_profile
    from .reconstruct import route

    best = None
    for start in starts:
        res = route([(start["lon"], start["lat"]), (dest["lon"], dest["lat"])], None)
        if not res["ok"] or len(res["coords"]) < 2:
            continue
        coords = [[c[0], c[1]] for c in res["coords"]]
        if _meters(tuple(coords[-1]), (dest["lon"], dest["lat"])) > END_TOLERANCE_M:
            continue
        if _meters(tuple(coords[0]), (start["lon"], start["lat"])) > START_TOLERANCE_M:
            continue  # il percorso non parte dalla partenza scelta
        straight = _meters((start["lon"], start["lat"]), (dest["lon"], dest["lat"])) / 1000
        computed = computed_payload(compute_profile(coords, dem, DEFAULT_PARAMS))
        if computed["distance_km"] > MAX_ONE_WAY_KM or computed["ascent_m"] < MIN_DPLUS:
            continue
        if straight and computed["distance_km"] > MAX_DETOUR * straight:
            continue
        dev = (computed["ascent_m"] - dplus) / dplus
        if best is None or abs(dev) < abs(best["dev"]):
            best = {"start": start, "coords": coords, "computed": computed, "dev": dev}
    return best


def _start_name(conn: Any, start: dict[str, Any]) -> str | None:
    """Il nome della partenza: il suo, il luogo vicino, o il paese entro 3 km."""
    from ..build.quality import start_place

    name = start.get("name") or start_place(conn, start["lon"], start["lat"])
    if not name:
        row = conn.execute(
            """select coalesce(name_it, name) from gazetteer
                where kind = any(%s) and ST_DWithin(geom::geography,
                      ST_SetSRID(ST_Point(%s, %s), 4326)::geography, 3000)
                order by geom <-> ST_SetSRID(ST_Point(%s, %s), 4326) limit 1""",
            (["paese", "frazione"], start["lon"], start["lat"], start["lon"], start["lat"]),
        ).fetchone()
        name = row[0] if row else None
    return name[:1].upper() + name[1:] if name else None


def propose(conn: Any, dem: Any, key: str, items: list[dict[str, Any]], names: dict) -> dict:
    """Record di una meta: voci dei libretti, percorso scelto, punteggio, esito."""
    dest = names[key]
    docs = sorted({e["doc"] for e in items})
    record: dict[str, Any] = {
        "id": "proposta-" + re.sub(r"[^a-z0-9]+", "-", norm(dest["name"])).strip("-"),
        "meta": dest,
        "voci": len(items),
        "libretti": docs,
        "sezioni": sorted({e["sezione"] for e in items if e.get("sezione")}),
        "anni": sorted({e["anno"] for e in items if e.get("anno")}),
        "fonti": sorted({e["url"] for e in items if e.get("url")})[:5],
    }
    climbs = [e["salita"] for e in items if e.get("salita")]
    if not climbs:
        return {**record, "esito": "senza dislivello"}
    named = Counter(e["da"] for e in items if e.get("da") and e["da"] in names).most_common(1)
    if named:
        s = names[named[0][0]]
        starts = [{"kind": s["kind"], "name": s["name"], "lon": s["lon"], "lat": s["lat"]}]
        climbs = [
            e["salita"] for e in items if e.get("da") == named[0][0] and e.get("salita")
        ] or climbs
    else:
        starts = trailheads(conn, dest["lon"], dest["lat"])
    dplus = statistics.median(climbs)
    best = best_route(dem, dest, starts, dplus)
    if not best:
        return {**record, "salita_libretti": dplus, "esito": "nessun percorso"}
    from ..build.documents import trails_along

    scales = [t["cai"] for t in trails_along(conn, best["coords"]) if t["km_on_route"] >= 0.3]
    diffs = Counter(e["difficolta"] for e in items if e.get("difficolta")).most_common(1)
    declared_diff = diffs[0][0] if diffs else None
    eles = [e["quota"] for e in items if e.get("quota")]
    ele_dev = best["computed"]["max_ele_m"] - statistics.median(eles) if eles else None
    # conferme: libretti diversi (sezione e anno), non i file: alcune sezioni caricano lo stesso
    # libretto più volte
    confirmations = len({(e.get("sezione"), e.get("anno")) for e in items})
    s = proposed_score(best["dev"], ele_dev, difficulty_match(declared_diff, scales), confirmations)
    start = {**best["start"], "name": _start_name(conn, best["start"])}
    record.update(
        {
            "salita_libretti": dplus,
            "quota_libretti": statistics.median(eles) if eles else None,
            "difficolta": declared_diff,
            "partenza": start,
            "calcolato": best["computed"],
            "scarto_salita": round(best["dev"], 3),
            "affidabilita": s,
            "conferme": confirmations,
            "esito": "pubblicabile" if s["punteggio"] >= 80 else f"sotto soglia ({s['punteggio']})",
        }
    )
    tracks = proposals_dir() / "tracce"
    tracks.mkdir(parents=True, exist_ok=True)
    (tracks / f"{record['id']}.json").write_text(json.dumps(best["coords"]), "utf-8")
    return record


def run(limit: int | None = None) -> dict[str, int]:
    """Mete dai libretti, percorsi e punteggi; scrive data/activities/proposte/record."""
    from ..db import connect
    from ..geo.elevation import TerrariumDem
    from ..http import PoliteClient

    out = proposals_dir() / "record"
    out.mkdir(parents=True, exist_ok=True)
    counts: Counter[str] = Counter()
    with PoliteClient(timeout=60) as client, connect() as conn:
        dem = TerrariumDem(data_dir() / "dem" / "mapterhorn", client, zoom=12)
        by_dest, names = collect(conn)
        keys = sorted(by_dest, key=lambda k: -len(by_dest[k]))[:limit]
        for key in keys:
            try:
                rec = propose(conn, dem, key, by_dest[key], names)
            except Exception as exc:  # una meta storta non ferma le altre
                conn.rollback()
                rec = {"id": "proposta-" + key.replace(" ", "-"), "esito": f"errore: {exc}"[:200]}
            (out / f"{rec['id']}.json").write_text(
                json.dumps(rec, ensure_ascii=False, indent=1), "utf-8"
            )
            counts[rec["esito"].split(" (")[0].split(":")[0]] += 1
    return dict(counts)
