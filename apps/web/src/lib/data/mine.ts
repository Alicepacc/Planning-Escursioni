// Le mie escursioni (ADR 0017): salvate e fatte, solo nel telefono. «salvati» è la stessa lista
// del planner (cordata:salvati), che vi aggiunge i piani.

export type ListName = 'salvati' | 'fatte';

export interface MineEntry {
	key: string;
	title: string;
	href: string;
	/** giorno in cui l'escursione è stata segnata (solo «fatte») */
	when?: string;
}

const KEYS: Record<ListName, string> = { salvati: 'cordata:salvati', fatte: 'cordata:fatte' };

export function list(name: ListName): MineEntry[] {
	try {
		const v = JSON.parse(localStorage.getItem(KEYS[name]) ?? '[]');
		return Array.isArray(v) ? v.filter((e) => e && typeof e.key === 'string') : [];
	} catch {
		return [];
	}
}

export function has(name: ListName, key: string): boolean {
	return list(name).some((e) => e.key === key);
}

/** Aggiunge o toglie; restituisce il nuovo stato, o null se il browser non salva. */
export function toggle(name: ListName, entry: MineEntry): boolean | null {
	const items = list(name);
	const was = items.some((e) => e.key === entry.key);
	const next = items.filter((e) => e.key !== entry.key);
	if (!was) next.unshift(name === 'fatte' ? { ...entry, when: today() } : entry);
	try {
		localStorage.setItem(KEYS[name], JSON.stringify(next.slice(0, 200)));
		return !was;
	} catch {
		return null;
	}
}

function today(): string {
	const d = new Date();
	return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
