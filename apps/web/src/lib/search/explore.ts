// Esplora (SPEC §5.1): filtri, preset, ordinamento e distanze sull'indice generato da
// services/ingest/src/cordata_ingest/build/explore.py. Funzioni pure, testate a parte.
// Le escursioni sono solo quelle delle locandine delle sezioni (ADR 0012): i sentieri del
// catasto sono un livello della mappa.

/** a: attività CAI dalla locandina; i: itinerario (la fixture, anch'essa da una locandina) */
export type ItemKind = 'a' | 'i';
export type RouteType = 'anello' | 'andata_ritorno' | 'traversata';
export type PlaceTag = 'lago' | 'cima' | 'rifugio' | 'acqua' | 'panorama';
/** attività stagionali (ADR 0016), dedotte da bosco e prati lungo la traccia, quota e parole */
export type SeasonTag = 'ciaspole' | 'foliage' | 'fioriture';
export type Tag = PlaceTag | SeasonTag;
export type Difficulty = 'T' | 'E' | 'EE' | 'EEA' | 'EAI';
export type SortKey = 'rilevanza' | 'distanza' | 'durata' | 'dislivello' | 'data';
export type BBox = [number, number, number, number];
export type LonLat = [number, number];

/** Voce dell'indice (nomi corti per tenere il file leggero). */
export interface ExploreItem {
	id: string;
	k: ItemKind;
	t: string;
	sub: string;
	src: string;
	date?: string | null;
	fut?: boolean;
	/** null quando il dato non è dichiarato e la traccia non è verificata */
	min: number | null;
	km: number | null;
	up: number | null;
	dn: number | null;
	max: number | null;
	d: string | null;
	ty: string;
	/** partenza; null se la gita non ha un punto affidabile sulla mappa (ADR 0013) */
	s: LonLat | null;
	b: BBox;
	p: number[];
	tag: string[];
	mo: number[];
	ok?: boolean;
	/** senza traccia: percorso non ricostruito (ADR 0013) */
	nt?: boolean;
	/** affidabilità della traccia 0-100 (ADR 0015) */
	r?: number;
	/** percorso proposto dalle mete dei libretti, calcolato da Cordata (ADR 0017) */
	pp?: boolean;
	/** giro in due giorni con una notte in rifugio (ADR 0018) */
	gg?: number;
	/** forma semplificata della traccia per le miniature (lon, lat) */
	ln?: number[][];
	/** deduplica (§7.5): altre proposte dello stesso itinerario; membro non canonico */
	alt?: number;
	hide?: boolean;
}

export interface ExploreIndex {
	schema: number;
	generated_at: string;
	items: ExploreItem[];
}

export interface NearFilter {
	lon: number;
	lat: number;
	label: string;
	km: number;
}

export interface Filters {
	text: string;
	minMinutes: number | null;
	maxMinutes: number | null;
	minKm: number | null;
	maxKm: number | null;
	maxUp: number | null;
	minUp: number | null;
	minEle: number | null;
	maxEle: number | null;
	difficulties: Difficulty[];
	types: RouteType[];
	tags: Tag[];
	month: number | null;
	/** sezioni organizzatrici (nomi come in `sectionOf`) */
	sections: string[];
	futureOnly: boolean;
	near: NearFilter | null;
	area: BBox | null;
}

export const EMPTY_FILTERS: Filters = {
	text: '',
	minMinutes: null,
	maxMinutes: null,
	minKm: null,
	maxKm: null,
	maxUp: null,
	minUp: null,
	minEle: null,
	maxEle: null,
	difficulties: [],
	types: [],
	tags: [],
	month: null,
	sections: [],
	futureOnly: false,
	near: null,
	area: null
};

export const TAG_LABEL: Record<PlaceTag, string> = {
	lago: 'Lago',
	cima: 'Cima',
	rifugio: 'Rifugio',
	acqua: 'Punto acqua',
	panorama: 'Panoramico'
};

export const SEASON_LABEL: Record<SeasonTag, string> = {
	ciaspole: 'Ciaspolate (inverno)',
	foliage: 'Foliage (autunno)',
	fioriture: 'Fioriture (giugno e luglio)'
};

export const TYPE_LABEL: Record<RouteType, string> = {
	anello: 'Anello',
	andata_ritorno: 'Andata e ritorno',
	traversata: 'Traversata'
};

export const MONTHS = [
	'gennaio',
	'febbraio',
	'marzo',
	'aprile',
	'maggio',
	'giugno',
	'luglio',
	'agosto',
	'settembre',
	'ottobre',
	'novembre',
	'dicembre'
];

export function haversineKm(a: LonLat, b: LonLat): number {
	const r = Math.PI / 180;
	const dLat = (b[1] - a[1]) * r;
	const dLon = (b[0] - a[0]) * r;
	const h =
		Math.sin(dLat / 2) ** 2 + Math.cos(a[1] * r) * Math.cos(b[1] * r) * Math.sin(dLon / 2) ** 2;
	return 2 * 6371 * Math.asin(Math.sqrt(h));
}

/** Sezione (o sezioni) organizzatrice: il campo `src` è «CAI Bolzano, 26/07/2026». */
export function sectionOf(item: ExploreItem): string {
	return item.src.replace(/,\s*\d{2}\/\d{2}\/\d{4}\s*$/, '').trim();
}

/** Sezioni presenti nell'indice, dalla più rappresentata. */
export function sectionsIn(items: ExploreItem[]): string[] {
	const count = new Map<string, number>();
	for (const i of items) if (!i.hide) count.set(sectionOf(i), (count.get(sectionOf(i)) ?? 0) + 1);
	return [...count].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).map(([s]) => s);
}

/** Le ciaspolate (EAI) sono un'etichetta a parte; "E-EE" vale per entrambe. */
function difficultyMatches(item: ExploreItem, wanted: Difficulty[]): boolean {
	if (!wanted.length) return true;
	if (!item.d) return false;
	const parts = item.d.toUpperCase().startsWith('EAI') ? ['EAI'] : item.d.toUpperCase().split('-');
	return parts.some((p) => wanted.includes(p as Difficulty));
}

/** «Panoramico» vale anche per le tracce che toccano una cima. */
function tagMatches(item: ExploreItem, tag: Tag): boolean {
	if (tag === 'panorama') return item.tag.includes('panorama') || item.tag.includes('cima');
	return item.tag.includes(tag);
}

function normalizeText(text: string): string {
	return text
		.toLowerCase()
		.normalize('NFD')
		.replace(/[̀-ͯ]/g, '')
		.replace(/[^a-z0-9]+/g, ' ')
		.trim();
}

export function textScore(item: ExploreItem, query: string): number {
	const words = normalizeText(query).split(' ').filter(Boolean);
	if (!words.length) return 1;
	const hay = normalizeText(`${item.t} ${item.sub} ${item.src}`);
	const hits = words.filter((w) => hay.includes(w)).length;
	return hits / words.length;
}

function intersects(a: BBox, b: BBox): boolean {
	return a[0] <= b[2] && a[2] >= b[0] && a[1] <= b[3] && a[3] >= b[1];
}

/** Dato sconosciuto (null): escluso quando il filtro su quel dato è attivo. */
function outside(value: number | null, min: number | null, max: number | null): boolean {
	if (min == null && max == null) return false;
	if (value == null) return true;
	return (min != null && value < min) || (max != null && value > max);
}

export function matches(item: ExploreItem, f: Filters): boolean {
	if (f.text && textScore(item, f.text) < 1) return false;
	if (outside(item.min, f.minMinutes, f.maxMinutes)) return false;
	if (outside(item.km, f.minKm, f.maxKm)) return false;
	if (outside(item.up, f.minUp, f.maxUp)) return false;
	if (outside(item.max, f.minEle, f.maxEle)) return false;
	if (!difficultyMatches(item, f.difficulties)) return false;
	if (f.types.length && !f.types.includes(item.ty as RouteType)) return false;
	if (f.tags.some((t) => !tagMatches(item, t))) return false;
	if (f.month != null && !item.mo.includes(f.month)) return false;
	if (f.sections.length && !f.sections.includes(sectionOf(item))) return false;
	if (f.futureOnly && !item.fut) return false;
	if (f.near && (!item.s || haversineKm(item.s, [f.near.lon, f.near.lat]) > f.near.km))
		return false;
	if (f.area && !intersects(item.b, f.area)) return false;
	return true;
}

export function filterItems(items: ExploreItem[], f: Filters): ExploreItem[] {
	return items.filter((item) => !item.hide && matches(item, f));
}

/** Rilevanza: aderenza al testo, poi tracce verificate, poi gite in programma. */
function relevance(item: ExploreItem, f: Filters): number {
	let score = textScore(item, f.text) * 10;
	if (item.ok || item.k === 'i') score += 2;
	if (item.fut) score += 1;
	return score;
}

export function sortItems(
	items: ExploreItem[],
	key: SortKey,
	f: Filters,
	origin: LonLat | null = null
): ExploreItem[] {
	const out = [...items];
	const from = f.near ? ([f.near.lon, f.near.lat] as LonLat) : origin;
	switch (key) {
		case 'distanza':
			if (from) {
				const dist = (i: ExploreItem) => (i.s ? haversineKm(i.s, from) : Infinity);
				out.sort((a, b) => dist(a) - dist(b));
			}
			break;
		case 'durata':
			out.sort((a, b) => (a.min ?? Infinity) - (b.min ?? Infinity));
			break;
		case 'dislivello':
			out.sort((a, b) => (a.up ?? Infinity) - (b.up ?? Infinity));
			break;
		case 'data':
			out.sort((a, b) => (b.date ?? '').localeCompare(a.date ?? ''));
			break;
		default:
			out.sort((a, b) => relevance(b, f) - relevance(a, f));
	}
	return out;
}

export interface Preset {
	id: string;
	label: string;
	apply: (f: Filters) => Filters;
	active: (f: Filters) => boolean;
}

function tagPreset(id: string, label: string, tag: Tag): Preset {
	return {
		id,
		label,
		apply: (f) => ({ ...f, tags: withTag(f.tags, tag) }),
		active: (f) => f.tags.includes(tag)
	};
}

/** Preset rapidi (§5.1, ADR 0016): attività stagionali, quota, durata. Ogni preset imposta
 * filtri visibili e modificabili. */
export const PRESETS: Preset[] = [
	tagPreset('ciaspole', 'Ciaspolate', 'ciaspole'),
	tagPreset('foliage', 'Foliage', 'foliage'),
	tagPreset('fioriture', 'Fioriture', 'fioriture'),
	tagPreset('laghi', 'Laghi alpini', 'lago'),
	{
		id: 'quota',
		label: 'Oltre 2500 m',
		apply: (f) => ({ ...f, minEle: 2500, maxEle: null }),
		active: (f) => f.minEle === 2500
	},
	{
		id: 'mezza',
		label: 'Mezza giornata',
		apply: (f) => ({ ...f, minMinutes: null, maxMinutes: 210 }),
		active: (f) => f.maxMinutes === 210 && f.minMinutes == null
	},
	{
		id: 'bambini',
		label: 'Facile con bambini',
		apply: (f) => ({ ...f, difficulties: ['T', 'E'], maxMinutes: 150, maxUp: 400 }),
		active: (f) => f.maxMinutes === 150 && f.maxUp === 400 && f.difficulties.join() === 'T,E'
	},
	tagPreset('panorama', 'Panoramico', 'panorama')
];

/** Prima l'attività della stagione: le ciaspolate d'inverno, le fioriture a inizio estate… */
const SEASON_FIRST: Record<number, string> = {
	12: 'ciaspole',
	1: 'ciaspole',
	2: 'ciaspole',
	3: 'ciaspole',
	6: 'fioriture',
	7: 'fioriture',
	8: 'laghi',
	9: 'foliage',
	10: 'foliage',
	11: 'foliage'
};

export function presetsFor(month: number): Preset[] {
	const first = SEASON_FIRST[month];
	const lead = PRESETS.filter((p) => p.id === first);
	return [...lead, ...PRESETS.filter((p) => p.id !== first)];
}

function withTag(tags: Tag[], tag: Tag): Tag[] {
	return tags.includes(tag) ? tags : [...tags, tag];
}

export interface Chip {
	key: keyof Filters | `tag:${Tag}` | `type:${RouteType}` | `diff:${Difficulty}` | `sez:${string}`;
	label: string;
}

function hm(minutes: number): string {
	const h = Math.floor(minutes / 60);
	const m = minutes % 60;
	return m ? `${h}:${String(m).padStart(2, '0')} h` : `${h} h`;
}

/** I filtri attivi come chip: ogni chip si può togliere con `removeChip`. */
export function chipsFor(f: Filters): Chip[] {
	const chips: Chip[] = [];
	if (f.text) chips.push({ key: 'text', label: `«${f.text}»` });
	if (f.minMinutes != null || f.maxMinutes != null) {
		const label =
			f.minMinutes != null && f.maxMinutes != null
				? `${hm(f.minMinutes)} – ${hm(f.maxMinutes)}`
				: f.maxMinutes != null
					? `fino a ${hm(f.maxMinutes)}`
					: `almeno ${hm(f.minMinutes!)}`;
		chips.push({ key: 'maxMinutes', label });
	}
	if (f.minKm != null || f.maxKm != null)
		chips.push({
			key: 'maxKm',
			label:
				f.minKm != null && f.maxKm != null
					? `${f.minKm}–${f.maxKm} km`
					: f.maxKm != null
						? `fino a ${f.maxKm} km`
						: `almeno ${f.minKm} km`
		});
	if (f.minUp != null || f.maxUp != null)
		chips.push({
			key: 'maxUp',
			label:
				f.minUp != null && f.maxUp != null
					? `${f.minUp}–${f.maxUp} m D+`
					: f.maxUp != null
						? `D+ fino a ${f.maxUp} m`
						: `D+ almeno ${f.minUp} m`
		});
	if (f.minEle != null) chips.push({ key: 'minEle', label: `sopra i ${f.minEle} m` });
	if (f.maxEle != null) chips.push({ key: 'maxEle', label: `sotto i ${f.maxEle} m` });
	for (const d of f.difficulties) chips.push({ key: `diff:${d}`, label: d });
	for (const t of f.types) chips.push({ key: `type:${t}`, label: TYPE_LABEL[t] });
	for (const t of f.tags)
		chips.push({
			key: `tag:${t}`,
			label: t in TAG_LABEL ? TAG_LABEL[t as PlaceTag] : SEASON_LABEL[t as SeasonTag]
		});
	if (f.month != null) chips.push({ key: 'month', label: `adatto a ${MONTHS[f.month - 1]}` });
	for (const s of f.sections) chips.push({ key: `sez:${s}`, label: s });
	if (f.futureOnly) chips.push({ key: 'futureOnly', label: 'solo in programma' });
	if (f.near) chips.push({ key: 'near', label: `entro ${f.near.km} km da ${f.near.label}` });
	if (f.area) chips.push({ key: 'area', label: "in quest'area" });
	return chips;
}

export function removeChip(f: Filters, key: Chip['key']): Filters {
	const cut = key.indexOf(':');
	const kind = cut < 0 ? key : key.slice(0, cut);
	const value = cut < 0 ? undefined : key.slice(cut + 1);
	switch (kind) {
		case 'tag':
			return { ...f, tags: f.tags.filter((t) => t !== value) };
		case 'type':
			return { ...f, types: f.types.filter((t) => t !== value) };
		case 'diff':
			return { ...f, difficulties: f.difficulties.filter((d) => d !== value) };
		case 'sez':
			return { ...f, sections: f.sections.filter((s) => s !== value) };
		case 'maxMinutes':
			return { ...f, minMinutes: null, maxMinutes: null };
		case 'maxKm':
			return { ...f, minKm: null, maxKm: null };
		case 'maxUp':
			return { ...f, minUp: null, maxUp: null };
		case 'futureOnly':
			return { ...f, futureOnly: false };
		case 'text':
			return { ...f, text: '' };
		default:
			return { ...f, [kind]: null };
	}
}
