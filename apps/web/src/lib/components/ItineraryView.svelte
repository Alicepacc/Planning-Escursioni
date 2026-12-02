<script lang="ts">
	// Scheda di un itinerario o di un'attività CAI (SPEC §5.2), ispirata alla locandina: valori
	// dichiarati dalla sezione (prevalgono) e valori calcolati sulla traccia ricostruita, con
	// l'esito della verifica. Funziona anche quando la locandina non dichiara tutto.
	import { resolve } from '$app/paths';
	import { onMount } from 'svelte';
	import MapView from '../map/MapView.svelte';
	import ElevationProfile from './ElevationProfile.svelte';
	import { planFromLine, planToParams } from '../planner/plan';
	import MetricsHeader from './MetricsHeader.svelte';
	import Icon from '../ui/Icon.svelte';
	import DiffPill from '../ui/DiffPill.svelte';
	import Trust from '../ui/Trust.svelte';
	import DifficultyBadge from './DifficultyBadge.svelte';
	import SafetyNote from './SafetyNote.svelte';
	import { formatDate, formatDuration, formatKm, formatMeters } from '../hiking/format';
	import { seasonMonths, seasonText } from '../hiking/season';
	import { download, fileName, toGpx, toKml, type TrackPoint } from '../export/gpx';
	import type { ItineraryDoc, TrailWayProps } from '../data/types';
	import TrailInfo from './TrailInfo.svelte';
	import { has, toggle } from '../data/mine';
	import { locate, remaining, OFF_TRACK_M } from '../hiking/position';

	interface Props {
		doc: ItineraryDoc;
	}
	let { doc }: Props = $props();

	const TYPE_LABEL: Record<string, string> = {
		anello: 'anello',
		traversata: 'traversata',
		andata_ritorno: 'andata e ritorno'
	};

	let index = $state<number | null>(null);
	const cursor = $derived<[number, number] | null>(
		index != null && doc.profile.points[index]
			? [doc.profile.points[index][2], doc.profile.points[index][3]]
			: null
	);

	function hmToMinutes(hm: string | null): number | null {
		if (!hm) return null;
		const [h, m] = hm.split(':').map(Number);
		return h * 60 + (m || 0);
	}

	const isActivity = $derived(doc.kind === 'attivita');
	// verificata: confronti tutti dentro le tolleranze, o affidabilità da 80 in su (ADR 0015)
	const verified = $derived(
		!doc.verification || doc.verification.status === 'auto_ok' || (doc.reliability ?? 0) >= 80
	);
	// percorso non ricostruito (ADR 0013): solo i dati della locandina e i punti trovati
	const hasLine = $derived(doc.line.length >= 2);
	const d = $derived(doc.declared);
	const c = $derived(doc.computed);

	// ritorno alla partenza di una traversata (ADR 0018): con il ritorno aggiunto i numeri sono
	// del giro intero, calcolati; quelli della locandina valgono per la sola traversata
	const ret = $derived(doc.return);
	const withReturn = $derived(!!ret?.kind);
	const startName = $derived(doc.start.nome || doc.stages[0]?.name || 'la partenza');

	// metriche: dichiarate se ci sono, altrimenti calcolate (e lo si dice)
	// con una traccia non verificata i valori calcolati potrebbero essere falsi: solo i dichiarati
	const fromTrack = <T,>(value: T): T | null => (verified || withReturn ? value : null);
	const dd = $derived(
		withReturn ? { ...d, duration: null, distance_km: null, ascent_m: null, descent_m: null } : d
	);
	const minutes = $derived(hmToMinutes(dd.duration) ?? fromTrack(Math.round(c.cai_forward_min)));
	const km = $derived(dd.distance_km ?? fromTrack(c.distance_km));
	const up = $derived(dd.ascent_m ?? fromTrack(c.ascent_m));
	const down = $derived(dd.descent_m ?? fromTrack(c.descent_m));
	const maxEle = $derived(d.max_ele_m ?? fromTrack(c.max_ele_m));
	const computedFields = $derived(
		[
			dd.duration == null && 'tempo',
			dd.distance_km == null && 'lunghezza',
			dd.ascent_m == null && 'salita',
			dd.descent_m == null && 'discesa'
		].filter(Boolean) as string[]
	);
	// il confronto con la locandina si fa sulla traversata della sezione, senza il ritorno
	const cmp = $derived(ret?.outbound ?? c);
	// traversata della locandina, o traccia che arriva a una meta senza il ritorno
	const outboundText = $derived(
		ret
			? `${ret.poster_type === 'traversata' ? 'La sezione ha fatto una traversata fino a' : 'La traccia della locandina arriva a'} ${ret.end_name || "l'ultima tappa"} (${formatKm(ret.outbound.distance_km)}, ${formatMeters(ret.outbound.ascent_m)} di salita)${ret.poster_type === 'traversata' ? '' : ' e non torna alla partenza'}`
			: ''
	);

	const stageMarkers = $derived(
		hasLine
			? doc.stages.map((s, i) => {
					const target = s.dist_km * 1000;
					const p = doc.profile.points.reduce((best, q) =>
						Math.abs(q[0] - target) < Math.abs(best[0] - target) ? q : best
					);
					return { n: i + 1, name: s.name, lon: p[2], lat: p[3], dist_km: s.dist_km };
				})
			: (doc.places ?? []).map((p, i) => ({ n: i + 1, ...p, dist_km: 0 }))
	);
	// l'ultimo punto coincide con la partenza negli anelli e nelle andate e ritorno
	const visibleMarkers = $derived(
		!hasLine
			? stageMarkers.filter(
					(m, i) => i === 0 || i < stageMarkers.length - 1 || m.name !== stageMarkers[0].name
				)
			: closesAtStart(stageMarkers)
				? stageMarkers.slice(0, -1)
				: stageMarkers
	);

	// «al Rifugio Fanes», «alla Capanna Cervino», «all'Ütia de Gran Fanes»
	function al(name: string): string {
		if (/^(capanna|baita|malga|casera|locanda|stua|cabina)\b/i.test(name)) return 'alla ';
		if (/^[aeiouàèéìòùü]/i.test(name)) return "all'";
		return 'al ';
	}

	// l'ultimo punto è di nuovo la partenza (stesso nome o a meno di 200 m circa)
	function closesAtStart(m: { name: string; lon: number; lat: number }[]): boolean {
		if (m.length < 2) return false;
		const [a, b] = [m[0], m[m.length - 1]];
		return (
			a.name === b.name || (Math.abs(a.lon - b.lon) < 0.0026 && Math.abs(a.lat - b.lat) < 0.0018)
		);
	}

	const checks = $derived.by(() => {
		const pct = (a: number, b: number) => ((a - b) / b) * 100;
		const rows: {
			label: string;
			declared: string;
			computed: string;
			delta: string;
			ok: boolean;
			rule: string;
		}[] = [];
		if (d.distance_km != null)
			rows.push({
				label: 'Lunghezza',
				declared: formatKm(d.distance_km),
				computed: formatKm(cmp.distance_km),
				delta: `${pct(cmp.distance_km, d.distance_km).toFixed(1)}%`,
				ok: Math.abs(pct(cmp.distance_km, d.distance_km)) <= 10,
				rule: '±10%'
			});
		if (d.ascent_m != null)
			rows.push({
				label: 'Salita',
				declared: formatMeters(d.ascent_m),
				computed: formatMeters(cmp.ascent_m),
				delta: `${pct(cmp.ascent_m, d.ascent_m).toFixed(1)}%`,
				ok: Math.abs(pct(cmp.ascent_m, d.ascent_m)) <= 15,
				rule: '±15%'
			});
		if (d.max_ele_m != null)
			rows.push({
				label: 'Quota massima',
				declared: formatMeters(d.max_ele_m),
				computed: formatMeters(cmp.max_ele_m),
				delta: `${Math.round(cmp.max_ele_m - d.max_ele_m)} m`,
				ok: Math.abs(cmp.max_ele_m - d.max_ele_m) <= 50,
				rule: '±50 m'
			});
		return rows;
	});

	const trailScales = $derived(
		[...new Set(doc.trails.map((t) => t.cai).filter(Boolean))].join(', ')
	);
	const season = $derived(
		seasonText(seasonMonths(maxEle ?? c.max_ele_m, doc.difficulty.cai ?? doc.difficulty.raw))
	);

	// come arrivare: coordinate della partenza
	const startLon = $derived(doc.start.lon ?? doc.line[0]?.[0] ?? 0);
	const startLat = $derived(doc.start.lat ?? doc.line[0]?.[1] ?? 0);
	const coordText = $derived(`${startLat.toFixed(5)}, ${startLon.toFixed(5)}`);

	// sentiero toccato sulla mappa (catasto come livello della mappa, ADR 0012)
	let trailWays = $state<TrailWayProps[] | null>(null);

	// azioni: salvate e fatte restano nel telefono (ADR 0017)
	let saved = $state(false);
	let done = $state(false);
	let shareNote = $state('');
	const savedKey = $derived(`${doc.kind}:${doc.id}`);

	onMount(() => {
		saved = has('salvati', savedKey);
		done = has('fatte', savedKey);
	});
	function flash(text: string) {
		shareNote = text;
		setTimeout(() => (shareNote = ''), 2500);
	}
	function mark(name: 'salvati' | 'fatte') {
		const next = toggle(name, { key: savedKey, title: doc.title, href: location.pathname });
		if (next == null) return flash('Impossibile salvare in questo browser.');
		if (name === 'salvati') saved = next;
		else done = next;
		flash(
			name === 'salvati'
				? next
					? 'Salvata: la trovi nel profilo.'
					: 'Tolta dalle salvate.'
				: next
					? 'Segnata come fatta.'
					: 'Tolta dalle fatte.'
		);
	}

	// vista percorso a tutto schermo (ADR 0017): si apre col tasto o con #percorso nell'indirizzo,
	// e si chiude col tasto indietro del telefono
	let full = $state(false);
	function openFull() {
		history.pushState({ percorso: true }, '', '#percorso');
		full = true;
	}
	function closeFull() {
		if (location.hash === '#percorso') history.back();
		full = false;
		stopWatch();
	}
	onMount(() => {
		const sync = () => {
			full = location.hash === '#percorso';
			if (!full) stopWatch();
		};
		sync();
		addEventListener('popstate', sync);
		return () => {
			removeEventListener('popstate', sync);
			stopWatch();
		};
	});

	// dove sono: la posizione si aggancia alla traccia; resta nel telefono
	let watchId = $state<number | null>(null);
	let me = $state<[number, number] | null>(null);
	let hereIndex = $state<number | null>(null);
	let offsetM = $state<number | null>(null);
	let geoNote = $state('');
	const left = $derived(hereIndex != null ? remaining(doc.profile.points, hereIndex) : null);
	function startWatch() {
		if (!navigator.geolocation) {
			geoNote = 'Questo dispositivo non dà la posizione.';
			return;
		}
		geoNote = 'Cerco la posizione…';
		watchId = navigator.geolocation.watchPosition(
			(pos) => {
				const { longitude, latitude } = pos.coords;
				me = [longitude, latitude];
				const hit = locate(doc.profile.points, longitude, latitude);
				offsetM = hit?.offsetM ?? null;
				hereIndex = hit && hit.offsetM <= OFF_TRACK_M ? hit.index : null;
				geoNote = '';
			},
			(err) => {
				geoNote =
					err.code === err.PERMISSION_DENIED
						? 'Posizione non concessa: si attiva dalle impostazioni del browser.'
						: 'Posizione non disponibile adesso.';
				stopWatch();
			},
			{ enableHighAccuracy: true, maximumAge: 10000 }
		);
	}
	function stopWatch() {
		if (watchId != null) navigator.geolocation?.clearWatch(watchId);
		watchId = null;
		me = null;
		hereIndex = null;
		offsetM = null;
	}
	// planner: la traccia campionata ogni 800 m, agganciata ai sentieri, con la difficoltà della
	// scheda (EE ammessa se la gita è EE)
	const plannerHref = $derived.by(() => {
		const grade = (doc.difficulty.cai ?? doc.difficulty.raw ?? '').toUpperCase();
		const maxDiff = grade.startsWith('EEA')
			? 3
			: grade.startsWith('EE')
				? 2
				: grade.startsWith('T')
					? 0
					: 1;
		const plan = planFromLine(
			doc.line.map(([lon, lat]) => ({ lon, lat })),
			{ maxDiff, name: doc.title }
		);
		return `${resolve('/pianifica')}?${planToParams(plan)}`;
	});
	// «Organizza un'uscita» precompilata con titolo, scheda e difficoltà
	const outingHref = $derived.by(() => {
		const params: [string, string][] = [['titolo', doc.title]];
		if (typeof location !== 'undefined') {
			params.push(['da', location.pathname.replace(resolve('/'), '/')]);
		}
		const grade = doc.difficulty.cai ?? doc.difficulty.raw;
		if (grade) params.push(['difficolta', grade]);
		const query = params.map(([k, v]) => `${k}=${encodeURIComponent(v)}`).join('&');
		return `${resolve('/uscite/nuova')}?${query}`;
	});
	const trackPoints = $derived<TrackPoint[]>(doc.profile.points.map((p) => [p[2], p[3], p[1]]));
	const sourceText = $derived(`${doc.attribution.join(' · ')} · generato da Cordata`);
	function exportGpx() {
		const wpts = stageMarkers.map((s, i) => ({
			name: `${s.n}. ${s.name}`,
			lon: s.lon,
			lat: s.lat,
			ele: doc.stages[i]?.ele_m
		}));
		download(
			toGpx(doc.title, trackPoints, wpts, sourceText),
			fileName(doc.title, 'gpx'),
			'application/gpx+xml'
		);
	}
	function exportKml() {
		download(
			toKml(doc.title, trackPoints, sourceText),
			fileName(doc.title, 'kml'),
			'application/vnd.google-earth.kml+xml'
		);
	}
	// indietro come in un'app: alla pagina precedente se c'è, altrimenti alla mappa
	function back() {
		if (history.length > 1 && document.referrer.startsWith(location.origin)) history.back();
		else location.assign(resolve('/mappa'));
	}
	// perché la traccia è affidabile: i confronti superati, la fonte e la data
	const trustText = $derived.by(() => {
		const ok = checks.filter((r) => r.ok).map((r) => r.label.toLowerCase());
		const what =
			ok.length > 1 ? `${ok.slice(0, -1).join(', ')} e ${ok[ok.length - 1]}` : (ok[0] ?? '');
		const who = isActivity ? doc.activity.organizers.join(', ') : 'la fonte';
		const when = isActivity && doc.activity.date ? ` (${formatDate(doc.activity.date)})` : '';
		return what
			? `${what.charAt(0).toUpperCase()}${what.slice(1)} ${ok.length > 1 ? 'coincidono' : 'coincide'} con la locandina di ${who}${when}; la linea segue i sentieri della carta.`
			: `La traccia segue i sentieri della carta e i punti della locandina di ${who}${when}.`;
	});

	// percorsi proposti dai libretti (ADR 0017)
	const proposedText = $derived.by(() => {
		const p = doc.proposed;
		if (!p) return '';
		const years =
			p.anni.length > 1 ? `dal ${p.anni[0]} al ${p.anni[p.anni.length - 1]}` : `nel ${p.anni[0]}`;
		const climb =
			p.salita_libretti && p.salita_andata
				? ` In salita: ${formatMeters(p.salita_libretti)} secondo i libretti, ${formatMeters(p.salita_andata)} sul percorso.`
				: '';
		return `Le sezioni ci vanno spesso: ${p.voci} proposte ${years} in ${p.sezioni.length} ${p.sezioni.length === 1 ? 'sezione' : 'sezioni'}. Il percorso parte da ${doc.start.nome} e segue i sentieri della carta fino alla meta, andata e ritorno.${climb}`;
	});

	async function share() {
		const data = { title: doc.title, text: doc.summary ?? doc.title, url: location.href };
		try {
			if (navigator.share) {
				await navigator.share(data);
				return;
			}
			await navigator.clipboard.writeText(location.href);
			shareNote = 'Link copiato.';
			setTimeout(() => (shareNote = ''), 2500);
		} catch {
			shareNote = '';
		}
	}
</script>

<svelte:head>
	<title>{doc.title} – Cordata</title>
	<meta
		name="description"
		content={doc.summary ?? `${doc.title}: ${formatKm(km)}, ${formatMeters(up)} di dislivello.`}
	/>
</svelte:head>

<div class="mappa">
	<MapView
		padding={{ top: 72, bottom: 48, left: 24, right: 56 }}
		bbox={doc.bbox}
		line={doc.line}
		lineColor="#174ea6"
		lineDashed={!verified}
		returnFrom={withReturn ? (ret?.from_index ?? null) : null}
		{cursor}
		stages={visibleMarkers}
		label="Mappa dell'itinerario"
		legend={['percorso']}
		onTrailClick={(ways) => (trailWays = ways)}
	/>
	{#if trailWays}
		<div class="info-sentiero">
			<TrailInfo ways={trailWays} onclose={() => (trailWays = null)} />
		</div>
	{/if}
	<div class="tondi">
		<button type="button" class="tondo" aria-label="Indietro" onclick={back}>
			<Icon name="indietro" size={22} stroke={2.4} />
		</button>
		<span></span>
		<button type="button" class="tondo" aria-label="Condividi" onclick={share}>
			<Icon name="condividi" size={21} />
		</button>
		{#if hasLine}
			<button type="button" class="tondo" aria-label="Percorso a tutto schermo" onclick={openFull}>
				<Icon name="espandi" size={20} />
			</button>
		{/if}
		<button
			type="button"
			class="tondo"
			aria-label={saved ? 'Togli dalle salvate' : 'Salva'}
			aria-pressed={saved}
			onclick={() => mark('salvati')}
		>
			<Icon name="salva" size={21} />
		</button>
		<button
			type="button"
			class="tondo"
			aria-label={done ? 'Togli dalle fatte' : 'Segna come fatta'}
			aria-pressed={done}
			onclick={() => mark('fatte')}
		>
			<Icon name="fatta" size={21} />
		</button>
	</div>
</div>

{#if full && hasLine}
	<div class="vista" role="dialog" aria-modal="true" aria-label="Percorso a tutto schermo">
		<div class="vista-mappa">
			<MapView
				padding={{ top: 80, bottom: 40, left: 30, right: 60 }}
				bbox={doc.bbox}
				line={doc.line}
				lineColor="#174ea6"
				lineDashed={!verified}
				returnFrom={withReturn ? (ret?.from_index ?? null) : null}
				{cursor}
				{me}
				stages={visibleMarkers}
				label="Mappa del percorso a tutto schermo"
				legend={['percorso']}
			/>
			<div class="vista-testa">
				<button type="button" class="tondo" aria-label="Chiudi" onclick={closeFull}>
					<Icon name="chiudi" size={22} stroke={2.4} />
				</button>
				<b>{doc.title}</b>
			</div>
		</div>
		<div class="vista-pannello">
			<ElevationProfile
				height={132}
				points={doc.profile.points}
				stages={stageMarkers.map((s) => ({ n: s.n, name: s.name, dist_km: s.dist_km }))}
				here={hereIndex}
				bind:index
			/>
			<div class="dove">
				<button
					type="button"
					class:attivo={watchId != null}
					aria-pressed={watchId != null}
					onclick={() => (watchId != null ? stopWatch() : startWatch())}
				>
					<Icon name="posizione" size={18} />
					{watchId != null ? 'Smetti di seguirmi' : 'Dove sono'}
				</button>
				<p role="status">
					{#if geoNote}
						{geoNote}
					{:else if left && hereIndex != null}
						Sei al km {formatKm(doc.profile.points[hereIndex][0] / 1000).replace(' km', '')} a
						{formatMeters(doc.profile.points[hereIndex][1])}: {left.target === 'meta'
							? 'alla cima'
							: "all'arrivo"} mancano <b>{formatKm(left.km)}</b>{left.upM
							? ` e ${formatMeters(left.upM)} di salita`
							: ''} (circa {formatDuration(left.minutes)}).
					{:else if offsetM != null}
						Sei a {formatKm(offsetM / 1000)} dalla traccia.
					{:else}
						La posizione resta nel telefono: serve solo a vederti sulla traccia.
					{/if}
				</p>
			</div>
		</div>
	</div>
{/if}

<article class="pagina scheda">
	{#if hasLine}
		<div class="striscia">
			<ElevationProfile
				compact
				height={96}
				points={doc.profile.points}
				stages={stageMarkers.map((s) => ({ n: s.n, name: s.name, dist_km: s.dist_km }))}
				bind:index
			/>
			<button type="button" class="espandi" onclick={openFull}>
				<Icon name="espandi" size={16} /> Mappa e profilo a tutto schermo
			</button>
		</div>
	{/if}
	<p class="tipo">
		{[TYPE_LABEL[doc.type] ?? doc.type, doc.group].filter(Boolean).join(' · ') || 'Escursione'}
	</p>
	<h1>{doc.title}</h1>
	<div class="tags">
		<DiffPill code={doc.difficulty.cai ?? doc.difficulty.raw} label />
		{#if ret?.due_giorni}
			<span class="proposto">2 giorni · notte in rifugio</span>
		{/if}
		{#if doc.proposed}
			<span class="proposto">Percorso proposto · {doc.reliability}%</span>
		{:else}
			<Trust ok={hasLine && verified} noTrack={!hasLine} score={doc.reliability ?? null} long />
		{/if}
	</div>
	<MetricsHeader
		{minutes}
		minutesNote={dd.duration
			? 'dichiarato dalla sezione'
			: verified || withReturn
				? withReturn
					? ret?.due_giorni
						? 'in due giorni, calcolato, senza soste'
						: 'giro intero, calcolato, senza soste'
					: 'calcolato, senza soste'
				: 'non dichiarato'}
		difficulty={doc.difficulty.cai ?? doc.difficulty.raw}
		{km}
		{up}
		{down}
		source={withReturn
			? `Giro intero con il ritorno ${ret?.kind === 'anello' ? 'ad anello' : 'per la stessa via'}, calcolato sulla traccia. Tempo netto (modello CAI): ${formatDuration(c.cai_forward_min)}; con soste (+20%) ${formatDuration(c.cai_forward_min * 1.2)}.`
			: verified
				? `${isActivity ? 'Valori della locandina' : 'Valori dichiarati'}${
						computedFields.length ? `; calcolati sulla traccia: ${computedFields.join(', ')}` : ''
					}. Tempo netto sulla traccia (modello CAI): ${formatDuration(c.cai_forward_min)}; con soste (+20%) ${formatDuration(c.cai_forward_min * 1.2)}.`
				: `Valori della locandina${computedFields.length ? `; non dichiarati: ${computedFields.join(', ')}` : ''}. Nessun valore calcolato: ${hasLine ? 'la traccia non è ancora verificata' : 'manca la traccia'}.`}
	/>
	{#if doc.summary}<p class="sintesi">{doc.summary}</p>{/if}

	{#if !hasLine}
		<details class="avviso" open>
			<summary>Percorso non disponibile sulla mappa</summary>
			<p>
				Non è stato possibile ricostruire il percorso dai dati della locandina: sulla mappa ci sono
				solo la partenza e i punti trovati. Per l'itinerario fa fede la locandina originale.
			</p>
			{#if doc.verification?.reasons.length}
				<ul>
					{#each doc.verification.reasons as r (r)}<li>{r}</li>{/each}
				</ul>
			{/if}
		</details>
	{:else if !verified}
		<details class="avviso" open>
			<summary>Traccia ricostruita automaticamente, non ancora verificata</summary>
			<p>
				La linea tratteggiata può non coincidere con il percorso della sezione: per i dettagli fa
				fede la locandina originale.
			</p>
			{#if doc.verification?.reasons.length}
				<ul>
					{#each doc.verification.reasons as r (r)}<li>{r}</li>{/each}
				</ul>
			{/if}
		</details>
	{/if}

	{#if ret && withReturn}
		<section class="ritorno">
			<h2>Il ritorno</h2>
			{#if ret.closing}
				<p>
					La traccia ricostruita si ferma a {ret.end_name || "l'ultima tappa"}, a {formatKm(
						ret.gap_m / 1000
					)} dalla partenza: il giro si chiude con <strong>{formatKm(ret.km?.totale ?? 0)}</strong>
					sui sentieri fino a {startName}, come nei numeri della locandina.
				</p>
			{:else if ret.kind === 'anello'}
				<p>
					{outboundText}. Per tornare a {startName} senza una seconda auto ti proponiamo un
					<strong>anello</strong>: si torna per altri sentieri, {formatKm(ret.km?.totale ?? 0)}.
					Sulla mappa è la linea a puntini.
				</p>
			{:else}
				<p>
					{outboundText}. Per tornare a {startName} si rifà <strong>la stessa via</strong>: il giro
					intero è un andata e ritorno. Sulla mappa il ritorno è la linea a puntini.
				</p>
				{#if ret.scartati.length}
					<p class="nota">Niente anello: {ret.scartati.join('; ')}.</p>
				{/if}
			{/if}
			{#if ret.due_giorni && ret.rifugio}
				<p class="lungo">
					<strong>In due giorni.</strong> In giornata il giro è troppo lungo ({formatDuration(
						c.cai_forward_min
					)} di cammino, soste escluse): si dorme {al(ret.rifugio.name)}<strong
						>{ret.rifugio.name}</strong
					>{ret.rifugio.ele_m ? ` (${formatMeters(ret.rifugio.ele_m)})` : ''}, dopo {formatDuration(
						ret.rifugio.giorno1_min
					)} di cammino; il secondo giorno {formatDuration(ret.rifugio.giorno2_min)}. Verifica che
					il rifugio sia aperto e prenota.
				</p>
			{:else if ret.lungo}
				<p class="lungo">
					<strong>In giornata è molto lungo:</strong>
					{formatDuration(c.cai_forward_min)} di cammino senza soste, quasi {formatDuration(
						c.cai_forward_min * 1.2
					)} con le soste.{#if ret.rifugio}
						&nbsp;Si può dividere in due giorni dormendo {al(ret.rifugio.name)}<strong
							>{ret.rifugio.name}</strong
						>: {formatDuration(ret.rifugio.giorno1_min)} il primo giorno, {formatDuration(
							ret.rifugio.giorno2_min
						)} il secondo (verifica che sia aperto e prenota).{/if}
				</p>
			{/if}
			{#if ret.kind === 'anello' && ret.trails?.length}
				<ul class="sentieri">
					{#each ret.trails as t, i (i)}
						<li>
							{#if t.cai}<DifficultyBadge code={t.cai} />{:else}<span></span>{/if}
							<span
								><strong>{t.ref}</strong>
								{t.name}{#if t.catasto}<span class="catasto">&nbsp;· catasto CAI</span>{/if}</span
							>
							<span class="dati">{formatKm(t.km)}</span>
						</li>
					{/each}
				</ul>
			{/if}
			{#if ret.kind === 'anello' && ret.km}
				<ul class="controlli">
					<li>
						{Math.round((100 * (ret.km.segnato ?? 0)) / Math.max(ret.km.totale, 0.01))}% su sentieri
						segnati
					</li>
					<li>
						{(ret.km.asfalto ?? 0) < 0.05
							? 'niente asfalto'
							: `${formatKm(ret.km.asfalto ?? 0)} su asfalto`}{(ret.km.strada_trafficata ?? 0) >=
						0.05
							? `, di cui ${formatKm(ret.km.strada_trafficata ?? 0)} su strade trafficate`
							: ''}
					</li>
					<li>non più difficile dell'andata ({ret.sac_max} nella scala SAC dei sentieri OSM)</li>
					<li>
						nessun sentiero chiuso, abbandonato o vietato a piedi; nessun tratto poco visibile
					</li>
				</ul>
				<p class="nota">
					Ritorno calcolato da Cordata sui sentieri di OpenStreetMap e del catasto CAI: non è il
					percorso della sezione. Controlla la carta e i cartelli sul posto.
				</p>
			{/if}
		</section>
	{:else if ret && !withReturn}
		<details class="avviso" open>
			{#if ret.poster_loop}
				<summary>La traccia non chiude il giro della locandina</summary>
				<p>
					La locandina descrive un giro che torna alla partenza, ma la traccia ricostruita finisce a
					{ret.end_name || "l'ultima tappa"}, a {formatKm(ret.gap_m / 1000)} da {startName}. Per il
					ritorno fa fede la locandina originale.
				</p>
			{:else}
				<summary>Traversata: serve un passaggio per tornare</summary>
				<p>
					Il percorso finisce a {ret.end_name || "l'arrivo"}, a {formatKm(ret.gap_m / 1000)} dalla partenza:
					servono due auto o un mezzo pubblico. Un ritorno a piedi non va: {ret.scartati.join(
						'; '
					)}.
				</p>
			{/if}
		</details>
	{/if}

	{#if doc.stages.length}
		<section>
			<h2>Tappe</h2>
			<ol class="tappe">
				{#each doc.stages as s, i (i)}
					<li>
						<span class="n">{i + 1}</span>
						<span class="nome"
							>{s.ritorno
								? `Ritorno a ${s.name}`
								: s.notte
									? `Notte ${al(s.name)}${s.name}`
									: s.name}</span
						>
						<span class="dati"
							>{formatMeters(s.ele_m)} · km {s.dist_km.toFixed(1).replace('.', ',')} · {formatDuration(
								s.cai_min
							)}</span
						>
					</li>
				{/each}
			</ol>
			<p class="nota">Tempi cumulati netti con il modello CAI, senza soste.</p>
		</section>
	{/if}

	<section>
		<h2>Sentieri percorsi</h2>
		{#if doc.trails.some((t) => t.km_on_route >= 0.3)}
			<ul class="sentieri">
				{#each doc.trails.filter((t) => t.km_on_route >= 0.3) as t (t.relation_id)}
					<li>
						<DifficultyBadge code={t.cai} />
						{#if t.osm2cai_id}
							<a href={resolve('/sentiero/[id]', { id: t.osm2cai_id })}
								><strong>{t.ref}</strong> {t.name}</a
							>
						{:else}
							<span><strong>{t.ref}</strong> {t.name}</span>
						{/if}
						<span class="dati">{formatKm(t.km_on_route)}</span>
					</li>
				{/each}
			</ul>
		{:else}
			<p class="nota">Nessun sentiero numerato del catasto lungo la traccia.</p>
		{/if}
		<p class="nota">
			{#if doc.networks.length}Itinerari citati: {doc.networks.join(', ')}.
			{/if}{#if doc.off_trail.length}Fuori sentiero: {doc.off_trail.join('; ')}.
			{/if}Difficoltà dichiarata: {doc.declared.difficulty ?? 'non indicata'}{#if trailScales};
				sentieri percorsi classificati {trailScales}{/if}.
		</p>
	</section>

	<section>
		<h2>Attrezzatura e periodo</h2>
		<ul>
			{#each doc.equipment as e (e)}<li>{e}</li>{/each}
			{#each doc.notes as n (n)}<li>{n}</li>{/each}
			{#if doc.map_reference}<li>Cartografia: {doc.map_reference}</li>{/if}
		</ul>
		<p class="nota">
			Periodo consigliato {season} (indicativo{#if maxEle}, dalla quota massima di {formatMeters(
					maxEle
				)}{/if}). Attrezzatura indicativa: verifica sempre la locandina e le condizioni.
		</p>
	</section>

	<section>
		<h2>Condizioni</h2>
		<p class="nota">
			Meteo alla partenza e in quota, zero termico, vento e bollettino valanghe per la data scelta
			arriveranno con la Fase 6. Prima di partire consulta le previsioni e, d'inverno, il bollettino
			<a href="https://avalanche.report" rel="external noopener" target="_blank">avalanche.report</a
			>.
		</p>
	</section>

	{#if hasLine || doc.start.lon != null}
		<section>
			<h2>Come arrivare</h2>
			<p>
				Partenza: <strong>{doc.start.nome || 'inizio della traccia'}</strong> · coordinate {coordText}
			</p>
			<p class="link">
				<a href="geo:{startLat},{startLon}?q={startLat},{startLon}">App di navigazione</a> ·
				<a
					href="https://www.google.com/maps/dir/?api=1&destination={startLat},{startLon}"
					rel="external noopener"
					target="_blank">Google Maps</a
				>
				·
				<a
					href="https://maps.apple.com/?daddr={startLat},{startLon}"
					rel="external noopener"
					target="_blank">Apple Mappe</a
				>
				·
				<a
					href="https://www.openstreetmap.org/?mlat={startLat}&mlon={startLon}#map=15/{startLat}/{startLon}"
					rel="external noopener"
					target="_blank">OpenStreetMap</a
				>
			</p>
			<p class="nota">Mezzi pubblici: in una fase successiva.</p>
		</section>
	{/if}

	{#if doc.proposals?.length || doc.related?.length || (doc.canonical && doc.canonical !== doc.id)}
		<section>
			<h2>Stesso itinerario e varianti</h2>
			{#if doc.canonical && doc.canonical !== doc.id}
				<p>
					Questa gita ripete un itinerario già in archivio:
					<a href={resolve('/attivita/[id]', { id: doc.canonical })}>scheda dell'itinerario</a>.
				</p>
			{/if}
			{#if doc.proposals?.length}
				<ul>
					{#each doc.proposals as p (p.id)}
						<li>
							<a href={resolve('/attivita/[id]', { id: p.id })}>Proposta da {p.section}</a>, {formatDate(
								p.date
							)}
						</li>
					{/each}
				</ul>
			{/if}
			{#if doc.related?.length}
				<p class="nota">Varianti: percorsi che ne ripercorrono buona parte.</p>
				<ul>
					{#each doc.related as r (r.id)}
						<li><a href={resolve('/attivita/[id]', { id: r.id })}>{r.title}</a></li>
					{/each}
				</ul>
			{/if}
		</section>
	{/if}
	{#if hasLine && verified}
		<aside class="fiducia">
			<span class="scudo"><Icon name="affidabile" size={24} stroke={2.2} /></span>
			<div>
				{#if doc.proposed}
					<b>Perché lo proponiamo</b>
					<p>{proposedText}</p>
				{:else}
					<b>Perché ci fidiamo di questa traccia</b>
					<p>{trustText}</p>
				{/if}
			</div>
		</aside>
	{/if}
	{#if hasLine && checks.length && !doc.proposed}
		<section class="confronto">
			<h2>
				Traccia ricostruita: confronto con {isActivity ? 'la locandina' : 'i dati dichiarati'}
			</h2>
			<p class="esito {verified ? 'ok' : 'rivedere'}">
				{verified ? 'Entro le tolleranze (auto_ok)' : 'Da rivedere'}
			</p>
			<table>
				<thead><tr><th></th><th>Locandina</th><th>Calcolato</th><th>Scarto</th></tr></thead>
				<tbody>
					{#each checks as row (row.label)}
						<tr>
							<th>{row.label}</th><td>{row.declared}</td><td>{row.computed}</td>
							<td class={row.ok ? 'ok' : 'ko'}
								>{row.delta} <span class="nota">({row.ok ? 'entro' : 'oltre'} {row.rule})</span></td
							>
						</tr>
					{/each}
				</tbody>
			</table>
			<p class="nota">
				{doc.reconstruction} Tempo DIN 33466 sui valori calcolati: {formatDuration(
					c.din_forward_min
				)}.
			</p>
		</section>
	{/if}

	<section class="attivita">
		<h2>
			{isActivity && doc.activity.future ? 'Gita in programma' : 'Da dove viene'}
		</h2>
		{#if doc.proposed}
			<p>
				La meta compare {doc.proposed.voci} volte in {doc.proposed.libretti}
				{doc.proposed.libretti === 1 ? 'libretto' : 'libretti'} annuali ({doc.proposed.sezioni.join(
					', '
				)}). Il percorso l'ha calcolato Cordata sui sentieri del catasto: non è la traccia di una
				gita della sezione.
			</p>
			<ul class="libretti">
				{#each doc.proposed.fonti as url, i (url)}
					<li>
						<a href={url} rel="external noopener" target="_blank">Libretto {i + 1}</a>
					</li>
				{/each}
			</ul>
		{:else}
			<p>
				Proposta da {doc.activity.organizers.join(', ')} per il
				<strong>{formatDate(doc.activity.date)}</strong>{doc.source_title
					? `, con il titolo «${doc.source_title}»`
					: ''}.
			</p>
		{/if}
		<p>
			Partenza: {[
				`${doc.start.nome || '–'}${doc.start.quota_m ? ` (${formatMeters(doc.start.quota_m)})` : ''}`,
				doc.start.comune,
				doc.start.ora ? `ritrovo ore ${doc.start.ora}` : ''
			]
				.filter(Boolean)
				.join(', ')}{doc.activity.transport ? ` · ${doc.activity.transport}` : ''}
		</p>
		<p class="nota">{doc.activity.signup_note}</p>
		<p class="link">
			{#if doc.activity.source_url}
				<a href={doc.activity.source_url} rel="external noopener" target="_blank"
					>{!/\.pdf(?:$|[?#])/i.test(doc.activity.source_url)
						? 'Pagina originale della sezione'
						: doc.activity.source_page
							? `Locandina originale (pagina ${doc.activity.source_page})`
							: 'Locandina originale'}</a
				>
				{#if doc.activity.future}
					· <a href={doc.activity.source_url} rel="external noopener" target="_blank"
						>Iscriviti sul sito della sezione</a
					>
				{/if}
			{:else}
				<span class="nota"
					>Locandina non pubblica: questa è la fixture di prova fornita dall'utente.</span
				>
			{/if}
		</p>
	</section>
	<section class="azioni" aria-label="Azioni">
		{#if hasLine}
			<button type="button" onclick={exportGpx}>Esporta GPX</button>
			<button type="button" onclick={exportKml}>Esporta KML</button>
		{/if}
		{#if hasLine}
			<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- il percorso viene da resolve() -->
			<a class="bottone" href={plannerHref}>Modifica nel planner</a>
		{/if}
	</section>

	<SafetyNote />

	<div class="barra-azioni">
		{#if shareNote}<p class="toast" role="status">{shareNote}</p>{/if}
		{#if isActivity && doc.activity.source_url}
			<!-- link esterno alla locandina della sezione -->
			<!-- eslint-disable svelte/no-navigation-without-resolve -->
			<a
				class="secondario"
				href={doc.activity.source_url}
				target="_blank"
				rel="noopener noreferrer"
				aria-label="Locandina originale della sezione"><Icon name="locandina" size={22} /></a
			>
			<!-- eslint-enable svelte/no-navigation-without-resolve -->
		{/if}
		<!-- eslint-disable-next-line svelte/no-navigation-without-resolve -- outingHref usa resolve() -->
		<a class="primario" href={outingHref}><Icon name="uscite" size={20} />Organizza uscita</a>
	</div>

	<footer class="attribuzione">
		{#each doc.attribution as a (a)}<span>{a}</span>{/each}
	</footer>
</article>

<style>
	/* mappa in alto a tutta larghezza, con i pulsanti tondi; la scheda le sale sopra */
	.mappa {
		position: relative;
		height: 40dvh;
		min-height: 260px;
	}
	/* sotto il profilo: apre la vista percorso */
	.espandi {
		display: flex;
		align-items: center;
		justify-content: center;
		gap: 0.4rem;
		width: 100%;
		min-height: 40px;
		margin-top: 0.15rem;
		border: 0;
		border-top: 1px solid var(--border);
		background: none;
		color: var(--accent);
		font: 600 0.85rem var(--font-body);
		cursor: pointer;
	}
	/* profilo subito sotto la mappa: si vedono insieme (ADR 0017) */
	.striscia {
		margin: -0.2rem 0 0.6rem;
		padding: 0.35rem 0.4rem 0.1rem;
		border-radius: var(--r-md);
		background: var(--surface);
		border: 1px solid var(--border);
	}
	.striscia :global(figcaption) {
		font-size: 0.78rem;
		padding: 0 0.3rem 0.2rem;
	}
	/* vista percorso: mappa a tutto schermo, profilo e posizione fissi in basso */
	.vista {
		position: fixed;
		inset: 0;
		z-index: 60;
		display: grid;
		grid-template-rows: minmax(0, 1fr) auto;
		background: var(--bg);
	}
	.vista-mappa {
		position: relative;
		min-height: 0;
	}
	.vista-mappa :global(.legenda),
	.vista-mappa :global(.maplibregl-ctrl-top-right) {
		top: calc(env(safe-area-inset-top) + 4rem);
	}
	.vista-testa {
		position: absolute;
		top: calc(env(safe-area-inset-top) + 0.7rem);
		left: 0.9rem;
		right: 0.9rem;
		z-index: 4;
		display: flex;
		align-items: center;
		gap: 0.6rem;
	}
	.vista-testa b {
		min-width: 0;
		overflow: hidden;
		text-overflow: ellipsis;
		white-space: nowrap;
		padding: 0.45rem 0.8rem;
		border-radius: 999px;
		background: var(--surface);
		box-shadow: var(--shadow);
		font: 600 0.92rem var(--font-body);
	}
	.vista-pannello {
		min-width: 0;
		overflow: hidden;
		padding: 0.6rem 0.9rem calc(0.8rem + env(safe-area-inset-bottom));
		background: var(--surface);
		border-radius: 18px 18px 0 0;
		box-shadow: 0 -6px 24px rgb(0 0 0 / 14%);
	}
	.vista-pannello :global(figure) {
		width: 100%;
	}
	.dove {
		display: flex;
		align-items: center;
		gap: 0.75rem;
	}
	.dove button {
		flex: none;
		display: inline-flex;
		align-items: center;
		gap: 0.4rem;
		min-height: 44px;
		padding: 0 1rem;
		border-radius: 999px;
		border: 1px solid var(--accent);
		background: var(--accent);
		color: var(--on-accent);
		font: 600 0.9rem var(--font-body);
		cursor: pointer;
	}
	.dove button.attivo {
		background: transparent;
		color: var(--accent);
	}
	.dove p {
		margin: 0;
		font-size: 0.85rem;
		color: var(--muted);
	}
	.dove p :global(b),
	.dove p b {
		color: var(--text);
	}
	.mappa :global(.legenda),
	.mappa :global(.maplibregl-ctrl-top-right) {
		top: calc(env(safe-area-inset-top) + 4rem);
	}
	.tondi {
		position: absolute;
		top: calc(env(safe-area-inset-top) + 0.7rem);
		left: 0.9rem;
		right: 0.9rem;
		z-index: 4;
		display: flex;
		gap: 0.6rem;
		pointer-events: none;
	}
	.tondi span {
		flex: 1;
	}
	.tondo {
		pointer-events: auto;
		display: grid;
		place-items: center;
		width: 44px;
		height: 44px;
		border: 0;
		border-radius: 50%;
		background: var(--surface);
		color: var(--text);
		box-shadow: 0 2px 10px rgb(0 0 0 / 18%);
		cursor: pointer;
	}
	.tondo[aria-pressed='true'] {
		background: var(--accent);
		color: var(--on-accent);
	}
	.scheda {
		position: relative;
		z-index: 2;
		margin-top: -22px;
		border-radius: 22px 22px 0 0;
		background: var(--bg);
		padding-top: 1.1rem;
		padding-bottom: 6.5rem;
	}
	.tags {
		display: flex;
		flex-wrap: wrap;
		align-items: center;
		gap: 0.4rem;
		margin: 0.2rem 0 0.8rem;
	}
	.fiducia {
		display: flex;
		gap: 0.7rem;
		margin: 0.4rem 0 0.9rem;
		padding: 0.8rem 0.9rem;
		border-radius: var(--r-md);
		background: color-mix(in srgb, var(--ok) 9%, var(--surface));
		border: 1px solid color-mix(in srgb, var(--ok) 25%, transparent);
	}
	.fiducia b {
		color: var(--ok);
	}
	.fiducia p {
		margin: 0.15rem 0 0;
		color: var(--muted);
		font-size: 0.88rem;
	}
	.scudo {
		color: var(--ok);
	}
	.barra-azioni {
		position: fixed;
		left: 0;
		right: 0;
		bottom: 0;
		z-index: 30;
		display: flex;
		gap: 0.6rem;
		padding: 0.7rem 1.1rem calc(0.7rem + env(safe-area-inset-bottom));
		background: color-mix(in srgb, var(--surface) 94%, transparent);
		backdrop-filter: blur(14px);
		border-top: 1px solid var(--border);
	}
	.barra-azioni a {
		display: inline-flex;
		align-items: center;
		justify-content: center;
		gap: 0.5rem;
		min-height: 50px;
		border-radius: 14px;
		font: 600 1rem var(--font-body);
		text-decoration: none;
	}
	.toast {
		position: absolute;
		left: 50%;
		bottom: calc(100% + 0.6rem);
		transform: translateX(-50%);
		margin: 0;
		padding: 0.5rem 0.9rem;
		border-radius: 999px;
		background: var(--text);
		color: var(--bg);
		font: 600 0.88rem var(--font-body);
		white-space: nowrap;
		box-shadow: var(--shadow);
	}
	.primario {
		flex: 1;
		background: var(--accent);
		color: var(--on-accent);
	}
	.secondario {
		width: 50px;
		flex: none;
		background: var(--chip);
		color: var(--text);
	}
	@media (min-width: 900px) {
		.barra-azioni {
			left: 50%;
			right: auto;
			transform: translateX(-50%);
			width: min(52rem, 100%);
			border-radius: 18px 18px 0 0;
		}
	}
	.info-sentiero {
		position: absolute;
		left: 0.6rem;
		right: 3.4rem;
		bottom: 2rem;
		max-height: calc(100% - 3rem);
		display: flex;
		z-index: 3;
	}
	@media (min-width: 900px) {
		.info-sentiero {
			right: auto;
			width: 360px;
		}
	}
	.tipo {
		margin: 0;
		font: 600 0.75rem var(--font-body);
		text-transform: uppercase;
		letter-spacing: 0.06em;
		color: var(--accent);
	}
	h1 {
		margin: 0.25rem 0 0.4rem;
		font-size: 1.75rem;
		line-height: 1.12;
	}
	.sintesi {
		margin: 0 0 0.75rem;
	}
	h2 {
		font-size: 1.1rem;
		margin: 1.25rem 0 0.4rem;
	}
	.avviso {
		border: 1px solid #e0b54a;
		background: color-mix(in srgb, #e0b54a 14%, var(--surface));
		border-radius: 10px;
		padding: 0.6rem 0.8rem;
		margin: 0 0 0.75rem;
	}
	.avviso summary {
		font-weight: 700;
		cursor: pointer;
	}
	.avviso p,
	.avviso ul {
		margin: 0.4rem 0 0;
		font-size: 0.9rem;
	}
	.attivita p {
		margin: 0.2rem 0;
	}
	.nota {
		color: var(--muted);
		font-size: 0.85rem;
	}
	.link a {
		font-weight: 600;
	}
	/* tappe come linea del tempo: numero nel cerchio, linea che le unisce */
	.tappe {
		list-style: none;
		padding: 0;
		margin: 0;
		display: grid;
		gap: 0;
	}
	.tappe li {
		position: relative;
		display: grid;
		grid-template-columns: 1.8rem 1fr;
		column-gap: 0.7rem;
		align-items: baseline;
		padding-bottom: 0.7rem;
	}
	.tappe li:not(:last-child)::before {
		content: '';
		position: absolute;
		left: calc(0.8rem - 1px);
		top: 1.7rem;
		bottom: 0.1rem;
		width: 2px;
		background: var(--border);
	}
	.tappe .n {
		grid-row: span 2;
		background: var(--surface);
		color: var(--accent);
		border: 2.5px solid var(--accent);
		border-radius: 50%;
		width: 1.6rem;
		height: 1.6rem;
		box-sizing: border-box;
		display: inline-flex;
		align-items: center;
		justify-content: center;
		font-weight: 700;
		font-size: 0.78rem;
	}
	.tappe .nome {
		font-weight: 600;
	}
	.dati {
		color: var(--muted);
		font-size: 0.9rem;
	}
	.sentieri {
		list-style: none;
		padding: 0;
		margin: 0;
		display: grid;
		gap: 0.35rem;
	}
	.sentieri li {
		display: grid;
		grid-template-columns: 3rem 1fr auto;
		gap: 0.5rem;
		align-items: center;
		min-height: 44px;
	}
	.lungo {
		padding: 0.6rem 0.75rem;
		border-radius: 10px;
		background: color-mix(in srgb, var(--rust) 10%, var(--surface));
	}
	.catasto {
		color: var(--muted);
		font-size: 0.85rem;
	}
	.controlli {
		list-style: none;
		padding: 0;
		margin: 0.75rem 0 0;
		display: grid;
		gap: 0.25rem;
	}
	.controlli li {
		padding-left: 1.5rem;
		position: relative;
	}
	.controlli li::before {
		content: '✓';
		position: absolute;
		left: 0.2rem;
		color: #2f7a4f;
		font-weight: 700;
	}
	table {
		width: 100%;
		border-collapse: collapse;
		font-size: 0.95rem;
	}
	th,
	td {
		text-align: left;
		padding: 0.35rem 0.4rem;
		border-bottom: 1px solid var(--border);
	}
	thead th {
		font-size: 0.8rem;
		color: var(--muted);
	}
	.ok {
		color: #2f7a4f;
	}
	.ko {
		color: #b3261e;
	}
	.esito {
		font-weight: 700;
		margin: 0.2rem 0 0.5rem;
	}
	.esito.rivedere {
		color: #9a6700;
	}
	.azioni {
		display: flex;
		flex-wrap: wrap;
		gap: 0.5rem;
		margin: 1.25rem 0 0.5rem;
		align-items: center;
	}
	.azioni button,
	.azioni .bottone {
		min-height: 44px;
		padding: 0 0.9rem;
		border-radius: 10px;
		border: 1px solid var(--border);
		background: var(--surface);
		color: inherit;
		font: inherit;
		font-weight: 600;
		cursor: pointer;
		display: inline-flex;
		align-items: center;
		text-decoration: none;
	}
	.attribuzione {
		margin-top: 1rem;
		display: flex;
		flex-wrap: wrap;
		gap: 0.25rem 0.75rem;
		font-size: 0.8rem;
		color: var(--muted);
	}
	.proposto {
		display: inline-flex;
		align-items: center;
		height: 1.6rem;
		padding: 0 0.55rem;
		border-radius: 8px;
		background: color-mix(in srgb, var(--rust) 14%, var(--surface));
		color: var(--rust);
		font: 600 0.8rem var(--font-body);
	}
	.libretti {
		display: flex;
		flex-wrap: wrap;
		gap: 0.3rem 1rem;
		list-style: none;
		padding: 0;
		margin: 0.4rem 0;
	}
</style>
