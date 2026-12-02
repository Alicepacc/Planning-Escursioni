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

# luoghi buoni per dare il nome alla partenza (non fermate, paline, appartamenti, né i
# parcheggi, che hanno spesso nomi commerciali come «Park Free»); alberghi e ristori solo se
# non c'è altro vicino
START_KINDS = (
    "localita",
    "rifugio",
    "frazione",
    "paese",
    "passo",
    "sella",
    "malga",
    "casera",
    "lago",
    "chiesa",
    "maso",
    "amenity:shelter",
    "tourism:alpine_hut",
)
START_KINDS_LAST = ("albergo", "ristoro")
GENERIC_START = {
    "pian",
    "piano",
    "passo",
    "forcella",
    "lago",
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
    "ponte",
    "piazza",
    "bivio",
    "incrocio",
    "centro",
}

MONTHS = (
    "gennaio|febbraio|marzo|aprile|maggio|giugno|luglio|agosto|settembre|ottobre|novembre|dicembre"
)
WEEKDAYS = "lunedì|martedì|mercoledì|giovedì|venerdì|sabato|domenica"
DATE_TITLE = re.compile(
    rf"(?i)^\s*(?:(?:{WEEKDAYS})\s+)?(?:\d{{1,2}}\s+)?(?:{MONTHS})(?:\s+\d{{4}})?\s*$"
)
DATE_TAIL = re.compile(r"\s*[-–(]?\s*\d{1,2}[./]\d{1,2}[./]\d{2,4}\)?\s*$")
# quote tra parentesi ovunque nel titolo, anche senza la parentesi di chiusura
ELE_PAREN = re.compile(r"\s*\(\s*(?:m\.?\s*)?\d[\d.]*\s*m\.?\s*(?:\)|$)", re.IGNORECASE)
# parole di servizio: il titolo è una riga del modulo, non il nome di una gita
SERVICE = re.compile(
    r"(?i)posti disponibili|organizza\s*:|iscrizion|quota di partecipazione|ora di partenza|"
    r"^ritrovo\b|^sez(?:\.|ione)\s|^commissione\b"
)
# sigle che restano maiuscole; le altre parole corte in maiuscolo («VAL», «COL») no
ACRONYMS = {"CAI", "SAT", "AVS", "DAV", "EE", "EEA", "EAI", "II", "III", "IV", "VI", "XX"}
PROVINCE = re.compile(r"\s*\((?:TN|BZ|BL|VI|TV|VR|BS|SO|UD|PN)\)", re.IGNORECASE)
ELE_INSIDE = re.compile(r"\s+m\.?t?\.?\s?\d\.?\d{3}\b", re.IGNORECASE)
EVENT_PREFIX = re.compile(
    r"(?i)^(?:gita|uscita|escursione|escursioni|alpinismo giovanile)"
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


# il titolo nomina una zona fuori da Alto Adige, Trentino e Bellunese: se la traccia è nella
# zona, è stata ricostruita su un omonimo (Palcoda in Val Tramontina → «Tamar» in Cadore)
OUTSIDE_ZONE = re.compile(
    r"(?i)friulan|friuli|carnic|carnia|pordenon|udine|tramontin|lombard|bresciano|valtellin|"
    r"bergamasc|lessinia|asiago|grappa|euganei|berici|cansiglio|pasubio"
)


def names_outside_zone(title: str) -> bool:
    return bool(OUTSIDE_ZONE.search(title))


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
    """Il luogo con nome più vicino all'inizio della traccia (entro 400 m; alberghi e ristori
    entro 250 m e solo se non c'è altro), escluse le parole generiche («Ponte», «Chiesa»)."""
    for kinds, meters in ((START_KINDS, START_MAX_DIST_M), (START_KINDS_LAST, 250)):
        rows = conn.execute(
            """
            select coalesce(name_it, name)
              from gazetteer
             where kind = any(%s)
               and ST_DWithin(geom::geography, ST_SetSRID(ST_Point(%s, %s), 4326)::geography, %s)
             order by geom <-> ST_SetSRID(ST_Point(%s, %s), 4326)
             limit 5
            """,
            (list(kinds), lon, lat, meters, lon, lat),
        ).fetchall()
        for (name,) in rows:
            if name and not is_generic_start(name):
                return name
    return None


def is_generic_start(name: str | None) -> bool:
    if not name:
        return True
    words = re.findall(r"[\wÀ-ÿ'’]+", name.lower())
    return len(name.strip()) < 4 or all(w in GENERIC_START or w in SMALL for w in words)


def _case(word: str, first: bool) -> str:
    """«AL» → «al», «BORGHI» → «Borghi»; sigle corte e numeri romani restano."""
    if not word.isupper():
        return word
    if not first and word.lower() in SMALL:
        return word.lower()
    letters = re.sub(r"[^A-Za-zÀ-ÿ]", "", word)
    if letters in ACRONYMS or re.fullmatch(r"[IVXLC]+", letters or "-"):
        return word
    return word.capitalize()


def _tidy(title: str) -> str:
    t = re.sub(r"[\u200b\u200c\u200d\u2060\ufeff]", "", title).strip()
    t = DATE_TAIL.sub("", t)
    t = PROVINCE.sub("", t)
    t = ELE_INSIDE.sub("", ELE_GARBAGE.sub("", ELE_PAREN.sub("", t))).strip(" –-:,")
    t = re.sub(r"^(?:Su|Sul|Sulla)\s+(?=[A-ZÀ-Ý])", "", t)  # «Su Anticima Monte Pelf»
    t = " ".join(_case(w, i == 0) for i, w in enumerate(t.split()))
    return t[:1].upper() + t[1:]


def _drop_event(title: str) -> str:
    """«Escursione ad anello del Sass Putia» → «Anello del Sass Putia»; «Gita sociale –
    Carega» → «Carega»; «Escursione al Bivacco Bedin» → «Bivacco Bedin»."""
    t = title
    m = re.match(r"(?i)^escursione\s+ad\s+anello\s+", t)
    if m:
        return "Anello " + t[m.end() :]
    stripped = EVENT_PREFIX.sub("", t, count=1)
    if stripped != t:
        # «Escursione al Bivacco Bedin»: la preposizione va via solo dopo «Escursione»
        stripped = re.sub(r"(?i)^(?:al|alla|allo|ai|alle|a|in)\s+", "", stripped)
    t = stripped
    return t[:1].upper() + t[1:] if t else t


# il nome di un gruppo della sezione («Gruppo Sci e Ciaspe I Neveganti»), non di un luogo
GROUP_NAME = re.compile(
    r"(?i)^gruppo\s+(?:sci|escursionism\w*|senior\w*|giovan\w*|alpinism\w*|famiglie|over)\b"
)
# quota scritta male in coda: «Cima Nuvolau mt 2’57»
ELE_GARBAGE = re.compile(r"\s+m\.?t?\.?\s*\d[\d.’']*\s*$", re.IGNORECASE)


def is_event(title: str) -> bool:
    """Data, nome di un evento o di un gruppo, riga di servizio: non dice dove si va."""
    t = title.strip()
    return not t or bool(
        DATE_TITLE.match(t) or SERVICE.search(t) or EVENT_WORDS.match(t) or GROUP_NAME.match(t)
    )


def is_bare_name(title: str) -> bool:
    """Un nome isolato («Paneveggio», «San Romedio»): dice dove, ma non che escursione è."""
    return not KIND_WORD.search(title) and len(re.findall(r"[A-Za-zÀ-ÿ]{3,}", title)) <= 2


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


def _shares_name(a: str, b: str) -> bool:
    """Vero se i due nomi hanno in comune una parola significativa («Montegal»)."""
    words = lambda s: {w.lower() for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", s)}  # noqa: E731
    return bool(words(a) & words(b))


def clear_title(doc: dict[str, Any]) -> tuple[str, bool]:
    """Titolo chiaro per la scheda e se è diverso da quello della locandina.

    - data, evento o riga di servizio → «Meta da Partenza» dalle tappe;
    - nome isolato → il nome intero della tappa che lo contiene («Zervoi» → «Monte Zervoi»),
      o il nome con la partenza («San Romedio da Sanzeno»): il nome noto resta;
    - gli altri restano, ripuliti (prefissi da evento, quote tra parentesi, maiuscole).
    """
    original = doc["title"]
    t = _drop_event(_tidy(original))
    stage_names = [s["name"] for s in doc.get("stages") or []]
    start = (doc.get("start") or {}).get("nome") or ""
    if is_event(t):
        t = route_title(doc) or t
    elif is_bare_name(t):
        full = next((n for n in stage_names if t.lower() in n.lower() and n != t), None)
        if full and KIND_WORD.search(full):
            t = full
        elif start and not is_generic_start(start) and not _shares_name(start, t):
            t = f"{t} da {start}"
    return t, t != original
