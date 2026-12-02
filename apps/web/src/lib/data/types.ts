// Formato dei documenti JSON prodotti da services/ingest/src/cordata_ingest/build/documents.py.
// I due file vanno tenuti allineati (campo `schema`).

export type CaiScale = 'T' | 'E' | 'EE' | 'EEA' | 'EAI';

/** [distanza m, quota m, lon, lat, minuti cumulati in andata (modello CAI)] */
export type ProfilePoint = [number, number, number, number, number];

export interface Profile {
	columns: string[];
	points: ProfilePoint[];
}

export interface ComputedStats {
	distance_km: number;
	ascent_m: number;
	descent_m: number;
	min_ele_m: number;
	max_ele_m: number;
	cai_forward_min: number;
	cai_backward_min: number;
	din_forward_min: number;
	din_backward_min: number;
	steep_m: number;
	gaps: number;
	method: {
		dem: string;
		step_m: number;
		smoothing_m: number;
		hysteresis_m: number;
		time_model: string;
		time_segment_m: number;
	};
}

export interface Difficulty {
	cai: CaiScale | null;
	raw: string | null;
}

export interface TrailDoc {
	schema: number;
	kind: 'sentiero';
	id: string;
	ref: string;
	name: string;
	name_de?: string | null;
	from: string;
	to: string;
	roundtrip: boolean;
	difficulty: Difficulty;
	network: string | null;
	operator: string | null;
	color: string;
	osmc_symbol: string | null;
	sda: number | null;
	validation_date: string | null;
	issues: { status: string; description: string; updated: string };
	values_source?: string | null;
	official: {
		distance_km: number | null;
		ascent_m: number | null;
		descent_m: number | null;
		duration_forward_min: number | null;
		duration_backward_min: number | null;
	};
	computed: ComputedStats;
	bbox: [number, number, number, number];
	line: [number, number][];
	profile: Profile;
	links: { osm2cai: string | null; osm: string | null };
	attribution: string[];
	generated_at: string;
}

export interface Stage {
	name: string;
	declared_ele_m: number | null;
	ele_m: number;
	dist_km: number;
	cai_min: number;
	offset_m: number;
	osm?: string;
	/** arrivo del ritorno aggiunto da Cordata: di nuovo alla partenza (ADR 0018) */
	ritorno?: boolean;
	/** rifugio dove si dorme nel giro in due giorni (ADR 0018) */
	notte?: boolean;
}

/** Sentiero del ritorno ad anello, dalle vie OSM percorse (ADR 0018). */
export interface ReturnTrail {
	ref: string;
	name: string;
	/** rete OSM: lwn sentiero locale, rwn/nwn/iwn alte vie e cammini */
	network: string | null;
	/** difficoltà CAI, solo per i sentieri locali */
	cai: CaiScale | null;
	km: number;
	/** nel catasto CAI validato (OSM2CAI, stato di accatastamento 3 o 4) */
	catasto: boolean;
	/** stato di percorribilità nel catasto, se c'è */
	stato: string | null;
}

/** Ritorno alla partenza di una traversata (ADR 0018). */
export interface ReturnInfo {
	/** null: nessun ritorno a piedi ragionevole, resta una traversata */
	kind: 'anello' | 'stessa_via' | null;
	poster_type: string | null;
	/** la locandina descrive un giro che la traccia non chiude */
	poster_loop: boolean;
	end_name: string;
	gap_m: number;
	/** la traversata come l'ha fatta la sezione (per il confronto con la locandina) */
	outbound: {
		distance_km: number;
		ascent_m: number;
		descent_m: number;
		max_ele_m: number;
		cai_forward_min: number;
	};
	/** perché non un anello (o non un ritorno a piedi) */
	scartati: string[];
	/** il giro si chiude col tratto mancante, come nei numeri della locandina */
	closing?: boolean;
	trails?: ReturnTrail[];
	km?: {
		totale: number;
		segnato?: number;
		sentiero?: number;
		sterrata?: number;
		asfalto?: number;
		strada_trafficata?: number;
	};
	sac_max?: string;
	/** in giornata è troppo lungo: due giorni con una notte in `rifugio` */
	due_giorni?: boolean;
	/** oltre 7 ore di cammino: in giornata è molto lungo */
	lungo?: boolean;
	/** rifugio sul percorso che divide meglio il giro in due giorni */
	rifugio?: {
		name: string;
		ele_m: number | null;
		lon: number;
		lat: number;
		dist_km: number;
		giorno1_min: number;
		giorno2_min: number;
	};
	/** indice di `line` e metri del profilo da cui comincia il ritorno */
	from_index?: number;
	from_m?: number;
}

export interface TrailOnRoute {
	relation_id: number;
	osm2cai_id: string | null;
	ref: string;
	name: string;
	cai: CaiScale | null;
	network: string | null;
	km_on_route: number;
}

export interface ItineraryDoc {
	/** affidabilità della traccia 0-100 (ADR 0015) */
	/** titolo della locandina, quando quello della scheda è stato reso più chiaro (ADR 0016) */
	/** percorso proposto dalle mete dei libretti, calcolato da Cordata (ADR 0017) */
	proposed?: {
		voci: number;
		libretti: number;
		sezioni: string[];
		anni: string[];
		fonti: string[];
		salita_libretti?: number | null;
		/** salita del percorso calcolato, solo andata (come quella dei libretti) */
		salita_andata?: number;
	};
	source_title?: string;
	/** ritorno alla partenza di una traversata (ADR 0018) */
	return?: ReturnInfo;
	reliability?: number;
	schema: number;
	/** itinerario (fixture) o attività CAI dell'archivio (build/activities.py) */
	kind: 'itinerario' | 'attivita';
	id: string;
	title: string;
	group: string;
	type: string;
	start: {
		nome: string;
		quota_m: number | null;
		comune: string;
		ora?: string;
		lon?: number;
		lat?: number;
	};
	difficulty: Difficulty;
	/** valori della locandina: possono mancare (null) */
	declared: {
		distance_km: number | null;
		ascent_m: number | null;
		descent_m: number | null;
		max_ele_m: number | null;
		duration: string | null;
		difficulty: string | null;
	};
	computed: ComputedStats;
	trails: TrailOnRoute[];
	networks: string[];
	off_trail: string[];
	stages: Stage[];
	equipment: string[];
	notes: string[];
	map_reference: string;
	/** sintesi composta dai soli dati (attività) */
	summary?: string;
	activity: {
		date: string | null;
		future?: boolean;
		organizers: string[];
		signup_note: string;
		source_url: string | null;
		source_page?: number | null;
		transport?: string | null;
	};
	/** deduplica (§7.5): itinerario canonico, proposte dello stesso itinerario, varianti */
	canonical?: string;
	proposals?: { id: string; section: string; date: string | null }[];
	related?: { id: string; title: string; relation: 'variante'; hausdorff_m: number }[];
	/** esito della ricostruzione automatica (attività) */
	verification?: {
		status: 'auto_ok' | 'da_rivedere' | 'fallita';
		reasons: string[];
		on_cited_share: number | null;
	};
	bbox: [number, number, number, number];
	/** vuota se il percorso non è stato ricostruito (ADR 0013) */
	line: [number, number][];
	/** senza traccia: i punti chiave trovati sulla mappa, partenza per prima */
	places?: { name: string; lon: number; lat: number }[];
	profile: Profile;
	reconstruction: string;
	attribution: string[];
	generated_at: string;
}

export interface TrailIndexEntry {
	id: string;
	ref: string;
	name: string;
	from: string;
	to: string;
	cai: CaiScale | null;
	km: number | null;
	up: number | null;
	min: number | null;
	sda: number | null;
	bbox: [number, number, number, number];
	issues: string;
}

/** Proprietà dei tratti di sentiero nel layer `sentieri` dei PMTiles. */
export interface TrailWayProps {
	refs: string;
	scale: string;
	scale_rank: number;
	scale_derived: boolean;
	sac: string;
	vis: string;
	hw: string;
	net: number;
	cai: string;
	rel: string;
	sda: number;
	color: string;
}

/** Partenza di un'escursione in Esplora (k: a attività dalla locandina, i itinerario). */
export interface MapPoint {
	id: string;
	lon: number;
	lat: number;
	k: string;
}
