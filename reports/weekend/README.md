# L'escursione del weekend (ADR 0016)

Data: 01/12/2026. Decisioni: [ADR 0016](../../docs/decisions/0016-escursione-del-weekend.md).

L'app diventa un elenco mirato per scegliere cosa fare nel weekend in Alto Adige, Trentino e
nel Bellunese: si apre la mappa, si imposta qualche filtro, si sceglie. Schermate (iPhone):
`app-weekend.jpg` (Scopri, Mappa, scorciatoia Ciaspolate, scheda con il titolo nuovo).

## Zona per luogo

Conta dove si trova l'escursione (almeno metà della traccia nelle province di Bolzano, Trento
e Belluno, confini OSM in `config/areas/zona.geojson`), non chi l'ha proposta.

| | Escursioni |
|---|---|
| Nell'app prima | 228 |
| Fuori zona (Prealpi venete: Asiago, Grappa, Lessinia, Piccole Dolomiti…) | −33 |
| In revisione: tappe lontane dalla traccia o titolo che nomina una zona fuori | −9 |
| Doppioni ricalcolati | +3 |
| **Nell'app ora** | **189** (173 nell'elenco, gli altri sono varianti dello stesso giro) |

## Titoli chiari

53 titoli su 189 sono stati resi chiari, il titolo della locandina resta in fondo alla scheda
(«Da dove viene»). Le regole:

- date, eventi, nomi di gruppi o sezioni, righe del modulo → **meta più alta e partenza** dalle
  tappe: «Domenica 22 febbraio 2026» → «Bivacco Menegazzi da Sarasin», «Sez. di Verona
  Commissione Escursionismo» → «Monte Civetta da Forcella Grava, ad anello», «Organizza: Posti
  disponibili: 45» → «Monte Corno»;
- nomi isolati: il nome resta, intero o con la partenza («Zervoi» → «Monte Zervoi», «San
  Romedio» → «San Romedio da Molini»);
- prefissi da evento, quote tra parentesi, maiuscole: «Escursione al bivacco Voltolina» →
  «Bivacco Voltolina», «Monte SECEDA da Santa Cristina» → «Monte Seceda da Santa Cristina».

La partenza prende il nome del luogo vicino all'inizio della traccia (non parcheggi con nomi
commerciali né parole generiche come «Pian» o «Ponte»). `python -m cordata_ingest.build titoli`
ricalcola i titoli in pochi secondi.

## Tappe numerate

Le tappe della scheda si mettono sulla traccia nel punto più vicino al luogo trovato sulla
carta: se il luogo era un omonimo lontano, il numero finiva in un punto qualsiasi con il nome
sbagliato. Prima: 71 tappe su 1.067 oltre 250 m dalla traccia, in 38 escursioni (scarto
mediano 9 m). Ora:

- le tappe lontane si tolgono (anche dalla frase di sintesi): restano 813 tappe, tutte entro
  250 m;
- se è lontana metà delle tappe, è la traccia a non seguire la locandina: l'escursione esce
  dall'app (6: Laghi di Sopranes, Vallon Popera, Cima Libera…);
- un titolo che nomina una zona fuori con la traccia dentro è un omonimo: esce (3, per esempio
  i borghi di Palcoda «Prealpi Friulane», ricostruiti su un «Tamar» in Cadore).

L'elenco è in `data/activities/revisione-tappe.json` (privato).

## Stagioni e quota

| Filtro | Escursioni | Come |
|---|---|---|
| Ciaspolate | 19 | difficoltà EAI o «ciaspole», «racchette da neve» nella scheda |
| Foliage | 40 | almeno il 40% della traccia nel bosco tra 900 e 2300 m, quota massima fino a 2500 m, percorribile a ottobre; o «larici», «colori d'autunno» |
| Fioriture | 49 | almeno il 20% della traccia in prati e pascoli sopra 1400 m, percorribile a giugno o luglio; o «fioriture», «rododendri» |
| Laghi alpini | 54 | un lago entro 250 m dalla traccia |
| Oltre 2000 / 2500 / 3000 m | 110 / 39 / 5 | quota massima |

Boschi e prati vengono dalle coperture OSM (110 mila aree; i larici sono segnati solo in 187
boschi, per questo il foliage guarda bosco e quota). Sono indicazioni, e l'app lo dice. Le
scorciatoie mettono per prima l'attività della stagione (a dicembre le ciaspolate); Scopri
propone «Da fare a dicembre».

## Il CAI nei crediti

Niente filtro per sezione né «gite in programma»; righe e schede mostrano la quota massima
invece della sezione e della data. La scheda dice in fondo da dove viene l'escursione (sezione,
data, titolo della locandina, link all'originale) e la pagina Fonti e licenze dà tutti i crediti.

## Aperti

- Ciaspolate: 19 sono poche. Molte locandine invernali restano sotto 80 di affidabilità
  (sulla neve si va su strade forestali e piste, non sui sentieri della carta).
- Le escursioni in revisione (9) e le 100 tracce più incerte: da guardare con la pagina di
  revisione.
- Gli indirizzi delle schede (slug) vengono ancora dal titolo della locandina.
