// «Dove sono» nella vista percorso (ADR 0017): la posizione si aggancia al punto più vicino del
// profilo e si calcola quanto manca alla meta. Funzioni pure, la posizione resta nel telefono.
import type { ProfilePoint } from '../data/types';

/** Oltre questa distanza dalla traccia la posizione non si aggancia. */
export const OFF_TRACK_M = 300;

function metersBetween(lon1: number, lat1: number, lon2: number, lat2: number): number {
	const r = Math.PI / 180;
	const dLat = (lat2 - lat1) * r;
	const dLon = (lon2 - lon1) * r;
	const h =
		Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * r) * Math.cos(lat2 * r) * Math.sin(dLon / 2) ** 2;
	return 2 * 6371000 * Math.asin(Math.sqrt(h));
}

/** Indice del punto del profilo più vicino e distanza dalla traccia in metri. */
export function locate(
	points: ProfilePoint[],
	lon: number,
	lat: number
): { index: number; offsetM: number } | null {
	if (!points.length) return null;
	let best = 0;
	let bestM = Infinity;
	for (let i = 0; i < points.length; i++) {
		const m = metersBetween(lon, lat, points[i][2], points[i][3]);
		if (m < bestM) {
			bestM = m;
			best = i;
		}
	}
	return { index: best, offsetM: Math.round(bestM) };
}

/** La meta: il punto più alto del percorso. */
export function summitIndex(points: ProfilePoint[]): number {
	let best = 0;
	for (let i = 1; i < points.length; i++) if (points[i][1] > points[best][1]) best = i;
	return best;
}

export interface Remaining {
	/** «meta» se la cima è ancora davanti, altrimenti «arrivo» */
	target: 'meta' | 'arrivo';
	km: number;
	upM: number;
	/** minuti netti con il modello CAI, dalla colonna dei tempi del profilo */
	minutes: number;
}

/** Quanto manca dalla posizione alla meta (se è davanti) o all'arrivo. */
export function remaining(points: ProfilePoint[], from: number): Remaining {
	const top = summitIndex(points);
	const to = from < top ? top : points.length - 1;
	let up = 0;
	for (let i = from + 1; i <= to; i++) {
		const dh = points[i][1] - points[i - 1][1];
		if (dh > 0) up += dh;
	}
	return {
		target: from < top ? 'meta' : 'arrivo',
		km: Math.max(0, (points[to][0] - points[from][0]) / 1000),
		upM: Math.round(up),
		minutes: Math.max(0, Math.round(points[to][4] - points[from][4]))
	};
}
