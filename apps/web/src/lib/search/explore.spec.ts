import { describe, expect, it } from 'vitest';
import {
	EMPTY_FILTERS,
	PRESETS,
	chipsFor,
	presetsFor,
	filterItems,
	haversineKm,
	removeChip,
	sectionOf,
	sectionsIn,
	sortItems,
	type ExploreItem
} from './explore';

function item(over: Partial<ExploreItem>): ExploreItem {
	return {
		id: 'x',
		k: 'a',
		t: 'Gita',
		sub: '',
		src: 'CAI Bolzano, 26/07/2026',
		min: 180,
		km: 8,
		up: 500,
		dn: 500,
		max: 1800,
		d: 'E',
		ty: 'anello',
		s: [11.35, 46.5],
		b: [11.3, 46.45, 11.4, 46.55],
		p: [],
		tag: [],
		mo: [6, 7, 8, 9, 10],
		...over
	};
}

describe('filtri di Esplora', () => {
	const lago = item({ id: 'lago', tag: ['lago'], min: 120, up: 300 });
	const ee = item({ id: 'ee', d: 'EE', min: 420, up: 1200, max: 2700, mo: [7, 8, 9] });
	const eai = item({
		id: 'eai',
		k: 'a',
		d: 'EAI',
		fut: true,
		mo: [12, 1, 2, 3],
		date: '2026-12-20'
	});
	const items = [lago, ee, eai];

	it('preset «Facile con bambini»', () => {
		const f = PRESETS.find((p) => p.id === 'bambini')!.apply(EMPTY_FILTERS);
		expect(filterItems(items, f).map((i) => i.id)).toEqual(['lago']);
	});

	it('difficoltà, stagione e solo attività in programma', () => {
		expect(filterItems(items, { ...EMPTY_FILTERS, difficulties: ['EE'] })).toEqual([ee]);
		expect(filterItems(items, { ...EMPTY_FILTERS, month: 1 })).toEqual([eai]);
		expect(filterItems(items, { ...EMPTY_FILTERS, futureOnly: true })).toEqual([eai]);
		expect(sectionOf(eai)).toBe('CAI Bolzano');
	});

	it('filtro per sezione organizzatrice, con chip', () => {
		const sat = item({ id: 'sat', src: 'SAT Pergine, 09/08/2026' });
		const cai2 = item({ id: 'cai2', src: 'CAI Bolzano, 12/04/2026' });
		expect(sectionsIn([sat, lago, cai2])).toEqual(['CAI Bolzano', 'SAT Pergine']);
		const f = { ...EMPTY_FILTERS, sections: ['SAT Pergine'] };
		expect(filterItems([sat, lago, cai2], f)).toEqual([sat]);
		expect(chipsFor(f).map((c) => c.label)).toEqual(['SAT Pergine']);
		expect(removeChip(f, 'sez:SAT Pergine').sections).toEqual([]);
	});

	it('«Panoramico» vale anche per chi tocca una cima', () => {
		const cima = item({ id: 'cima', tag: ['cima'] });
		expect(filterItems([cima, lago], { ...EMPTY_FILTERS, tags: ['panorama'] })).toEqual([cima]);
	});

	it('distanza da un luogo e area della mappa', () => {
		const far = item({ id: 'far', s: [12.5, 46.9], b: [12.4, 46.8, 12.6, 47.0] });
		const near = { lon: 11.35, lat: 46.5, label: 'Bolzano', km: 10 };
		expect(filterItems([lago, far], { ...EMPTY_FILTERS, near })).toEqual([lago]);
		expect(filterItems([lago, far], { ...EMPTY_FILTERS, area: [12, 46.7, 13, 47.1] })).toEqual([
			far
		]);
		expect(Math.round(haversineKm([11.35, 46.5], [11.35, 46.6]))).toBe(11);
	});

	it('ordinamenti e chip removibili', () => {
		expect(sortItems(items, 'durata', EMPTY_FILTERS)[0].id).toBe('lago');
		expect(sortItems(items, 'rilevanza', EMPTY_FILTERS)[0].id).toBe('eai');
		const f = { ...EMPTY_FILTERS, tags: ['lago' as const], maxMinutes: 210 };
		const chips = chipsFor(f);
		expect(chips.map((c) => c.label)).toEqual(['fino a 3:30 h', 'Lago']);
		expect(removeChip(f, 'tag:lago').tags).toEqual([]);
		expect(removeChip(f, 'maxMinutes').maxMinutes).toBeNull();
	});
});

describe('gite senza punto sulla mappa (ADR 0013)', () => {
	const vicina = item({ id: 'vicina', s: [11.36, 46.5] });
	const senza = item({ id: 'senza', s: null, nt: true });
	it('restano nell elenco ma non nel filtro per distanza', () => {
		expect(filterItems([vicina, senza], EMPTY_FILTERS).map((i) => i.id)).toEqual([
			'vicina',
			'senza'
		]);
		const near = { ...EMPTY_FILTERS, near: { lon: 11.35, lat: 46.5, km: 10, label: 'qui' } };
		expect(filterItems([vicina, senza], near).map((i) => i.id)).toEqual(['vicina']);
	});
	it('vanno in fondo nell ordine per distanza', () => {
		const sorted = sortItems([senza, vicina], 'distanza', EMPTY_FILTERS, [11.35, 46.5]);
		expect(sorted.map((i) => i.id)).toEqual(['vicina', 'senza']);
	});
});

describe('attività stagionali e quota (ADR 0016)', () => {
	it('mette per prima l attività della stagione', () => {
		expect(presetsFor(12)[0].id).toBe('ciaspole');
		expect(presetsFor(7)[0].id).toBe('fioriture');
		expect(presetsFor(10)[0].id).toBe('foliage');
		expect(presetsFor(4).map((p) => p.id)).toEqual(PRESETS.map((p) => p.id));
	});
	it('filtra per etichetta stagionale e per quota minima', () => {
		const neve = item({ id: 'neve', tag: ['ciaspole'], max: 1900 });
		const alta = item({ id: 'alta', tag: [], max: 3100 });
		const ciaspole = PRESETS.find((p) => p.id === 'ciaspole')!.apply(EMPTY_FILTERS);
		expect(filterItems([neve, alta], ciaspole).map((i) => i.id)).toEqual(['neve']);
		const quota = PRESETS.find((p) => p.id === 'quota')!.apply(EMPTY_FILTERS);
		expect(filterItems([neve, alta], quota).map((i) => i.id)).toEqual(['alta']);
		expect(chipsFor(ciaspole).map((c) => c.label)).toEqual(['Ciaspolate (inverno)']);
	});
});
