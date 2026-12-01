import { describe, expect, it } from 'vitest';
import { locate, remaining, summitIndex } from './position';
import type { ProfilePoint } from '../data/types';

// salita di 2 km fino a 1800 m, poi discesa di 1 km (dist_m, ele, lon, lat, minuti)
const points: ProfilePoint[] = [
	[0, 1200, 11.0, 46.0, 0],
	[1000, 1500, 11.01, 46.0, 30],
	[2000, 1800, 11.02, 46.0, 60],
	[3000, 1600, 11.03, 46.0, 75]
];

describe('dove sono sulla traccia', () => {
	it('aggancia la posizione al punto più vicino e dice quanto è lontana', () => {
		const here = locate(points, 11.0101, 46.0001);
		expect(here?.index).toBe(1);
		expect(here?.offsetM).toBeLessThan(30);
		expect(locate([], 11, 46)).toBeNull();
	});

	it('conta distanza, salita e tempo fino alla cima, poi fino all arrivo', () => {
		expect(summitIndex(points)).toBe(2);
		expect(remaining(points, 0)).toEqual({ target: 'meta', km: 2, upM: 600, minutes: 60 });
		expect(remaining(points, 1)).toEqual({ target: 'meta', km: 1, upM: 300, minutes: 30 });
		expect(remaining(points, 2)).toEqual({ target: 'arrivo', km: 1, upM: 0, minutes: 15 });
	});
});
