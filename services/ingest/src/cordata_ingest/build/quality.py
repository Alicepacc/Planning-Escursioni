"""Controlli di qualità delle schede per l'app (ADR 0016): tappe sulla traccia, nome della
partenza, titoli chiari.

- **Tappe**: la scheda numera i luoghi della locandina sulla traccia, nel punto più vicino a
  dove il luogo è stato trovato sulla carta. Se il luogo trovato è lontano dalla traccia (un
  omonimo, o un luogo che il percorso non tocca) il numero finirebbe lungo la traccia in un
  punto qualsiasi con un nome sbagliato: quelle tappe si tolgono. Se sono lontane metà delle
  tappe, è la traccia a non seguire la locandina e l'escursione va in revisione.
- **Partenza**: il nome viene dal luogo vicino all'inizio della traccia, non da una parola
  generica della locandina («Pian», «Parcheggio»).
- **Titoli**: il titolo dice dove si va. Date, nomi di eventi («Gita sociale», «Marronata
  sezionale»), righe di servizio («Posti disponibili») e nomi isolati si sostituiscono con
  un titolo costruito dal percorso: la meta più alta e la partenza.
"""

from __future__ import annotations

import re
from typing import Any

STAGE_MAX_OFFSET_M = 250
START_MAX_DIST_M = 400

# luoghi buoni per dare il nome alla partenza (non fermate, paline, appartamenti…)
START_KINDS = (
    "parcheggio",
    "localita",
    "rifugio",
    "albergo",
    "frazione",
    "paese",
    "passo",
    "sella",
    "malga",
    "casera",
    "lago",
    "chiesa",
    "ristoro",
    "maso",
    "amenity:shelter",
    "tourism:alpine_hut",
)
GENERIC_START = {
    "pian",
    "piano",
    "parcheggio",
    "piazzale",
    "chiesa",
    "paese",
    "valle",
    "albergo",
    "rifugio",
    "malga",
    "località",
    "localita",
}

MONTHS = (
    "gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre"
)
WEEKDAYS = "lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica"
DATE_TITLE = re.compile(
    rf"(?i)^\s*(?:(?:{WEEKDAYS})\s+)?(?:\d{{1,2}}\s+)?(?:{MONTHS})(?:\s+\d{{4}})?\s*$"
)
DATE_TAIL = re.compile(r"\s*[-–(]?\s*\d{1,2}[./]\d{1,2}[./]\d{2,4}\)?\s*$")
ELE_TAIL = re.compile(r"\s*\(\s*(?:m\.?\s*)?\d[\d.]*\s*m?\s*\)\s*$")
# parole di servizio: il titolo è una riga del modulo, non il nome di una gita
SERVICE = re.compile(r"(?i)posti disponibili|organizza\s*:|iscrizion|quota di partecipazione")
EVENT_PREFIX = re.compile(
    r"(?i)^(?:gita|uscita|escursione|escursioni)"
    r"(?:\s+(?:sociale|giovanile|intersezionale|sezionale|estiva|invernale|notturna|"
    r"di gruppo))?\s*(?:[:–-]\s*)?"
)
EVENT_WORDS = re.compile(
    r"(?i)^(?:marronata|castagnata|gita|uscita|escursione|escursioni|sezionale|sociale|"
    r"giovanile|giovani|seniores|senior|intersezionale|notturna|estiva|invernale|programma|"
    r"attività|attivita|\s|[–:,-])*$"
)
# un titolo con una di queste parole dice già che tipo di luogo è la meta
KIND_WORD = re.compile(
    r"(?i)\b(?:rifugio|rif\.|bivacco|monte|cima|cime|lago|laghi|passo|forcella|malga|malghe|"
    r"casera|val|valle|croda|col|piz|punta|sasso|ferrata|sentiero|anello|giro|traversata|"
    r"alpe|alm|hütte|spitze|joch|see|santuario|forte|cresta|torre|corno|dosso|sella|pala|"
    r"altopiano|gruppo|ghiacciaio|cascat\w*|forra|baita|ciaspolata)\b"
)
SMALL = {
    "di",
    "de",
    "da",
    "del",
    "dei",
    "della",
    "delle",
    "degli",
    "e",
    "al",
    "alla",
    "ai",
    "a",
    "ad",
    "in",
    "con",
    "per",
    "sul",
    "sulla",
    "dal",
    "dalla",
    "il",
    "lo",
    "la",
    "le",
}


def split_stages(stages: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str]]:
    """Tappe sulla traccia e nomi di quelle lontane."""
    kept = [s for s in stages if (s.get("offset_m") or 0) <= STAGE_MAX_OFFSET_M]
    far = [s["name"] for s in stages if (s.get("offset_m") or 0) > STAGE_MAX_OFFSET_M]
    return kept, far


def stages_off_route(stages: list[dict[str, Any]]) -> bool:
    """Vero se almeno due tappe e almeno metà sono lontane: la traccia non segue la locandina."""
    _, far = split_stages(stages)
    return len(far) >= 2 and len(far) * 2 >= len(stages)


def start_place(conn: Any, lon: float, lat: float) -> str | None:
    """Il luogo con nome più vicino all'inizio della traccia (entro 400 m)."""
    row = conn.execute(
        """
        select coalesce(name_it, name)
          from gazetteer
         where kind = any(%s)
           and ST_DWithin(geom::geography, ST_SetSRID(ST_Point(%s, %s), 4326)::geography, %s)
         order by geom <-> ST_SetSRID(ST_Point(%s, %s), 4326)
         limit 1
        """,
        (list(START_KINDS), lon, lat, START_MAX_DIST_M, lon, lat),
    ).fetchone()
    return row[0] if row else None


def is_generic_start(name: str | None) -> bool:
    if not name:
        return True
    words = re.findall(r"[\wÀ-ÿ'’]+", name.lower())
    return len(name.strip()) < 4 or all(w in GENERIC_START or w in SMALL for w in words)


def _tidy(title: str) -> str:
    t = DATE_TAIL.sub("", title.strip())
    t = ELE_TAIL.sub("", t).strip(" –-:,")
    # «Cima Libera Rifugio Biasi AL Bicchiere» → «… al Bicchiere»
    words = t.split()
    words = [
        w.lower() if i and w.lower() in SMALL and w.isupper() else w for i, w in enumerate(words)
    ]
    return " ".join(words)


def _drop_event(title: str) -> str:
    """«Escursione ad anello del Sass Putia» → «Anello del Sass Putia»; «Gita sociale –
    Carega» → «Carega»; «Escursione al Bivacco Bedin» → «Bivacco Bedin»."""
    t = title
    m = re.match(r"(?i)^escursione\s+ad\s+anello\s+", t)
    if m:
        return "Anello " + t[m.end() :]
    t = EVENT_PREFIX.sub("", t, count=1)
    t = re.sub(r"(?i)^(?:al|alla|allo|ai|alle|a|in)\s+", "", t)
    return t[:1].upper() + t[1:] if t else t


def is_vague(title: str, stage_names: list[str]) -> bool:
    t = title.strip()
    if not t or DATE_TITLE.match(t) or SERVICE.search(t) or EVENT_WORDS.match(t):
        return True
    if KIND_WORD.search(t):
        return False
    # un nome isolato («Paneveggio», «Colesei», «Merano 2000») non dice che escursione è
    return len(re.findall(r"[A-Za-zÀ-ÿ]{3,}", t)) <= 2


def route_title(doc: dict[str, Any]) -> str | None:
    """«Meta da Partenza» dalle tappe sulla traccia: la meta è la tappa più alta."""
    stages = doc.get("stages") or []
    start = (doc.get("start") or {}).get("nome") or ""
    if not stages:
        return None
    top = max(stages, key=lambda s: s.get("ele_m") or 0)["name"]
    loop = doc.get("type") == "anello"
    if not start or start == top or top in start:
        return top
    return f"{top} da {start}" + (", ad anello" if loop else "")


def clear_title(doc: dict[str, Any]) -> tuple[str, bool]:
    """Titolo chiaro per la scheda e se è diverso da quello della locandina."""
    original = doc["title"]
    t = _drop_event(_tidy(original))
    stage_names = [s["name"] for s in doc.get("stages") or []]
    if is_vague(t, stage_names):
        # un nome isolato che è anche una tappa: il nome intero della tappa («Monte Ortigara»)
        full = next((n for n in stage_names if t and t.lower() in n.lower() and n != t), None)
        better = full if full and KIND_WORD.search(full) else route_title(doc)
        if better:
            t = better
    return t, t != original
