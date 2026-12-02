# Ritorno alla partenza per le traversate (ADR 0018)

Data: 02/12/2026. Decisioni: [ADR 0018](../../docs/decisions/0018-ritorno-per-le-traversate.md).

Delle escursioni dalle locandine nell'app, **71 hanno una traccia che finisce lontano dalla
partenza** (più di 500 m). Per ognuna Cordata ha calcolato un ritorno ad anello sui sentieri e il
ritorno per la stessa via, e ha controllato i sentieri del ritorno tratto per tratto, sulle vie
OSM davvero percorse.

| Esito | Escursioni |
|---|---|
| Anello (di cui 3 chiusure di un giro quasi chiuso) | 17 |
| Andata e ritorno per la stessa via | 30 |
| Restano traversate: serve un passaggio | 18 |
| Giri della locandina che la traccia non chiude | 6 |

Le altre escursioni senza il tipo nella locandina prendono la forma della traccia (anello o
andata e ritorno) invece di «traversata».

## Che cosa si controlla nei sentieri del ritorno

Per ogni tratto del ritorno: la via OSM, se fa parte di un sentiero segnato (relazione
escursionistica, catasto CAI), il tipo di strada e il fondo, la scala SAC, la visibilità, i tag
di accesso. Un anello va bene se:

- almeno il 75% è su sentieri segnati;
- l'asfalto è al massimo 1,5 km (e il 20%), le strade trafficate al massimo 300 m;
- non è più difficile dell'andata (scala SAC entro quella della difficoltà della locandina e dei
  sentieri dell'andata);
- nessun sentiero è «non percorribile» o «percorribile parzialmente» nel catasto CAI; niente
  sentieri abbandonati, vietati a piedi, vie ferrate (se l'escursione non è EEA); al massimo
  300 m di sentieri non ufficiali o poco visibili;
- non ricalca l'andata per più di un terzo;
- il giro sta in 8 ore di cammino e non dura più del 40% (almeno un'ora) oltre la stessa via.

Due cose emerse dal controllo e corrette:

- **accesso**: le strade con `access=no` ma `foot=yes` (strade forestali, la Strada del Re a
  Campogrosso) sono aperte a chi va a piedi: non contano come vietate;
- **ferrate**: la relazione OSM della Ferrata Strobel comprende il sentiero di discesa; il
  ritorno usa solo quello (scala T2) e la scheda lo dice («solo il sentiero di accesso»).

E una regola: se la locandina descrive un giro, non si propone l'andata e ritorno (sarebbe
un'altra gita) e l'anello deve tornare con i numeri della locandina.

## Controllo a vista

Le mappe di tutti gli anelli (vista a tutto schermo dell'app, ritorno a puntini):
`anelli-1.jpg`, `anelli-2.jpg`. Tutti e 17 seguono sentieri plausibili, senza tratti su strada
o deviazioni strane: per esempio Cima Castellaz torna per la Baita Segantini, il Nuvolau per i
sentieri 439 e 443, Cima Juribrutto per i 695, 629 e 623 passando dai laghi di Bocche.

Nella scheda (`scheda-anello.jpg`, `scheda-altri.jpg`): i numeri sono del giro intero, la
sezione «Il ritorno» dice che cosa ha fatto la sezione, il ritorno proposto, i sentieri usati e i
controlli superati; le traversate rimaste e i giri non chiusi hanno un avviso.

## Escursione per escursione

### Anelli (17)

| Escursione | Traccia della locandina | Ritorno | Giro intero | Sentieri del ritorno | Asfalto | SAC max |
|---|---|---|---|---|---|---|
| Nuvolau Gruppo del Nuvolau | 3,5 km fino a Nuvolau | 5,3 km, 99% segnato | 8,8 km, 520 m, 3:16 | AV1, 439 (T), 443 (E) | 0,2 km | T3 |
| Cima Castellaz Gruppo Pale di San Martino | 2,9 km fino a Castellaz | 5,2 km, 89% segnato | 8,2 km, 411 m, 2:40 | R01, SI, Ciclopedonale Caoria.Paneveggio | 0,1 km | T2 |
| Cima Juribrutto | 4,2 km fino a Cima Juribrutto | 6,8 km, 100% segnato | 10,9 km, 832 m, 4:24 | 695 (E), 629 (E), 623 (E) | 0,0 km | T2 |
| Ferrata Strobel | 4,4 km fino a Punta Fiames | 8,6 km, 92% segnato | 13,0 km, 984 m, 5:18 | Via Ferrata Strobel (solo il sentiero di accesso), 202 (E), 201 (T), 208, CdD14 | 0,1 km | T2 |
| Monte Toac, 2319m, e Piccola Forcella Latemar, 2526m | 5,9 km fino a Forcella del Latemar | 4,5 km, 100% segnato | 10,4 km, 809 m, 4:14 | 517B (E), 17B, 17, AP (E), 21, SI, Sagenweg, Dolomites World Heritage Geotrail 8, 517 (E) | 0,1 km | T3 |
| Lago di Erdemolo e Rifugio Sette Selle | 7,2 km fino a Rifugio Sette Selle | chiusura, 2,8 km, 100% segnato | 9,9 km, 702 m, 3:48 | 343 (E), TL, Percorso Miniera Palu | 0,2 km | T2 |
| Rifugio Faloria da Rio Gere | 9,8 km fino a Rifugio Faloria | 4,9 km, 92% segnato | 14,6 km, 1015 m, 5:35 | 212 (E), 206 (E) | 0,0 km | T3 |
| Croda Rossa | 14,1 km fino a Fiames | 9,7 km, 84% segnato | 23,9 km, 764 m, 6:52 | CdD13, CdD14, 208, SI | 0,3 km | T2 |
| Pietralba e le sue malghe | 6,2 km fino a Pietralba | chiusura, 2,4 km, 97% segnato | 8,5 km, 242 m, 2:21 | 2 | 0,0 km | - |
| Monte Piana | 10,6 km fino a Monte Piana | chiusura, 2,0 km, 78% segnato | 12,5 km, 591 m, 4:03 | AV3, 122 (E), SI | 0,2 km | T2 |
| Alla Lupa del Lagorai e Cima Panarotta | 3,3 km fino a Cima Panarotta | 3,0 km, 96% segnato | 6,3 km, 508 m, 2:38 | 308 (E) | 0,3 km | T2 |
| Alla Lupa e Cima Panarotta *(doppione nascosto)* | 3,3 km fino a Cima Panarotta | 3,0 km, 96% segnato | 6,3 km, 508 m, 2:38 | 308 (E) | 0,3 km | T2 |
| Monte Seceda da Santa Cristina | 8,6 km fino a Monte Seceda | 11,3 km, 95% segnato | 19,8 km, 1230 m, 6:55 | 6, Dolomites World Heritage Geotrail 11, 1, 4A, 2, 6A, 32, Sentiero della leggenda, 32A | 0,2 km | T2 |
| Col Becher da Malga Bosc Brusa' | 6,5 km fino a Col Becher | 8,3 km, 87% segnato | 14,8 km, 1305 m, 6:26 | 689 (E), 692 (E), Dolomites World Heritage Geotrail 39 | 0,6 km | T2 |
| Dalla Capanna Alpina al Lago Lagazuoi / Val Badia | 4,0 km fino a Lech | 5,9 km, 100% segnato | 9,9 km, 758 m, 4:02 | AV1, 20B, 11, Dolomites World Heritage Geotrail 13 | 0,0 km | T2 |
| Pic - Monte Pic - Pitschberg da Col Raiser P3 | 5,8 km fino a Monte Pic | 6,1 km, 98% segnato | 11,8 km, 806 m, 4:26 | 6, 2, 1A, 1 | 1,1 km | T3 |
| I Segni della Memoria Sentiero della Pace | 9,1 km fino a Bocche | 12,2 km, 100% segnato | 21,3 km, 1211 m, 7:27 | 633 (E), 621 (E), 623 (E), 626 (E), SdP, P18 | 0,0 km | T2 |

### Andata e ritorno per la stessa via (30)

| Escursione | Andata | Giro intero | Perché non un anello |
|---|---|---|---|
| Rifugio Fonda Savio da Lago d'Antorno | 3,5 km fino a Fonda Savio | 7,0 km, 2:48 | ricalca l'andata per il 76%; solo il 71% su sentieri segnati |
| Cima Sas de Formedal da Mareson | 6,9 km fino a Coi | 13,8 km, 5:52 | solo il 22% su sentieri segnati |
| Col Margherita | 5,3 km fino a Cima Col Margherita | 10,5 km, 3:10 | ricalca l'andata per il 96% |
| Passo Duran - Rif. Pramperet Gruppo Tamer - San Sebastiano | 11,4 km fino a Pramperet | 22,8 km, 7:04 | solo il 74% su sentieri segnati; anello di 11,5 ore |
| Rifugio Antelao | 4,8 km fino a Rifugio Antelao | 9,7 km, 3:47 | 2,3 km su asfalto; anello di 7,2 ore contro 3,8 ore |
| Montegal - Valmorel | 5,7 km fino a Col delle Poiatte | 11,3 km, 3:22 | solo il 71% su sentieri segnati |
| Rifugio Auronzo | 4,1 km fino a Rifugio Auronzo | 8,1 km, 2:55 | 0,4 km di sentiero poco visibile |
| Bivacco Voltolina | 4,3 km fino a Forcella Grande | 8,7 km, 5:23 | 4,3 km su asfalto |
| Weißhorn - Corno Bianco da Passo di Lavazè | 6,6 km fino a Corno BIANCO | 13,1 km, 4:02 | tratti più difficili dell'andata (T4) |
| Vallès da Forcella Venegia | 12,5 km fino a Capanna Cervino | 24,9 km, 7:52 | solo il 72% su sentieri segnati |
| Cortina d’Ampezzo, tra Olimpiadi e sostenibilità | 10,9 km fino a Col Tondo | 21,7 km, 7:15 | solo il 0% su sentieri segnati; 1,3 km su asfalto |
| Malga Bosc Brusa' da Valt | 3,4 km fino a Malga Bosch Brusà | 6,8 km, 2:50 | solo il 17% su sentieri segnati; anello di 4,3 ore contro 2,8 ore |
| Da Baita Paradiso al rifugio Fuciade | 7,4 km fino a Fuciade | 14,8 km, 4:20 | anello di 12,4 ore |
| Traversata Latemar *(doppione nascosto)* | 5,7 km fino a Rifugio Torre di Pisa | 11,4 km, 4:28 | solo il 70% su sentieri segnati; 3,4 km su asfalto |
| Da Pescul al Monte Fertazza | 5,6 km fino a Rifugio Ristoro Belvedere | 11,1 km, 3:51 | solo il 45% su sentieri segnati |
| Monte Zervoi | 2,6 km fino a Monte Zervoi | 5,2 km, 2:32 | solo il 71% su sentieri segnati; 1,2 km di sentiero poco visibile; anello di 5,3 ore contro 2,5 ore |
| Traversata Latemar | 5,7 km fino a Rifugio Torre di Pisa | 11,4 km, 4:28 | solo il 70% su sentieri segnati; 3,4 km su asfalto |
| Rifugio Città di Carpi | 6,0 km fino a Carpi | 12,0 km, 3:47 | solo il 65% su sentieri segnati |
| Attraversata Cembra - Lago Santo - Salorno | 3,4 km fino a Lago Santo | 6,8 km, 2:40 | solo il 7% su sentieri segnati |
| Lago di Tret da Lago Smeraldo | 11,8 km fino a Tret | 23,6 km, 7:09 | 4,2 km su asfalto |
| Alla Lupa del Lagorai e Cima Panarotta | 2,5 km fino a Cima Panarotta | 5,0 km, 2:18 | 0,9 km su asfalto; 0,6 km su strade trafficate |
| Bivacco Menegazzi da Sarasin | 4,2 km fino a Malga Cavallera | 8,5 km, 3:11 | solo il 12% su sentieri segnati; 1,6 km su asfalto |
| Forca Rossa da Passo San Pellegrino | 8,9 km fino a Forca Rossa | 17,8 km, 5:21 | solo il 48% su sentieri segnati |
| Il Cammino delle Terre Sospese – Tappa 1 | 12,7 km fino a Lisignago | 25,3 km, 7:59 | solo il 68% su sentieri segnati; 5,3 km su asfalto; anello di 9,8 ore |
| Martellerhütte - Rifugio Martello da Alpengasthof Schönblick - Albergo Alpino Schönblick | 4,3 km fino a Rifugio Martello | 8,6 km, 3:07 | 0,3 km su strade trafficate; anello di 5,2 ore contro 3,1 ore |
| Becco di Filadonna da Passo del Sommo | 8,8 km fino a Casarotta | 17,6 km, 7:52 | solo il 50% su sentieri segnati; 1,7 km su asfalto; anello di 13,8 ore |
| Cima Fertazza | 6,0 km fino a Cima Fertazza | 12,1 km, 3:37 | solo il 27% su sentieri segnati |
| Monte Cornetto | 8,0 km fino a Rifugio Campogrosso | 15,9 km, 6:46 | solo il 52% su sentieri segnati |
| Alle pendici delle Vette Feltrine | 7,2 km fino a Croce d'Aune | 14,3 km, 4:35 | ricalca l'andata per il 44%; solo il 65% su sentieri segnati |
| Il Perimetro del Trentino – Tappa 30 • Alb. Monte Baldo – Baita Fos-ce | 10,7 km fino a Rifugio Baita Fos-ce | 21,5 km, 6:38 | solo il 70% su sentieri segnati; 0,4 km su strade trafficate |

### Restano traversate (18)

| Escursione | Percorso | Motivi |
|---|---|---|
| Rifugio Bristot al Nevegal | 15,5 km, arrivo a Puos (8,6 km dalla partenza) | solo il 69% su sentieri segnati; 5,4 km su asfalto; 0,5 km di sentiero poco visibile; anello di 18,9 ore; stessa via di 11,5 ore |
| Rifugio Campogrosso | 12,4 km, arrivo a Pian delle Fugazze (3,5 km dalla partenza) | 1,8 km su asfalto; anello di 9,6 ore; stessa via di 9,0 ore |
| Monte Corno | 21,2 km, arrivo a Bocca Caset (2,3 km dalla partenza) | solo il 70% su sentieri segnati; 5,9 km su asfalto; anello di 13,6 ore; stessa via di 15,3 ore |
| Monte Brugnol | 14,0 km, arrivo a Baesa (3,7 km dalla partenza) | solo il 50% su sentieri segnati; 3,1 km su asfalto; anello di 9,6 ore; stessa via di 14,1 ore |
| Forcella Valtrigona | 11,6 km, arrivo a Ponte Salton (4,3 km dalla partenza) | solo il 68% su sentieri segnati; 4,3 km su asfalto; anello di 14,6 ore; stessa via di 8,8 ore |
| Parco Naturale Paneveggio | 14,7 km, arrivo a Capanna Cervino (0,7 km dalla partenza) | ricalca l'andata per il 51%; solo il 50% su sentieri segnati; stessa via di 9,1 ore |
| Monte Ziolera | 10,9 km, arrivo a Lago delle Buse (1,2 km dalla partenza) | solo il 68% su sentieri segnati; stessa via di 8,1 ore |
| Gruppo del Latemar | 12,8 km, arrivo a Passo Pampeago (1,0 km dalla partenza) | solo il 0% su sentieri segnati; 0,4 km su asfalto; stessa via di 10,6 ore |
| Passo di Pra Castron | 18,0 km, arrivo a Malga Tuena (2,2 km dalla partenza) | tratti più difficili dell'andata (T4); anello di 12,5 ore; stessa via di 17,1 ore |
| Cima Carega | 15,1 km, arrivo a Ossario del Pasubio (3,1 km dalla partenza) | anello di 8,9 ore; stessa via di 11,8 ore |
| Villamontagna, Cima Calisio, Lago di Santa Colomba, Fornace | 18,1 km, arrivo a Fornace (5,2 km dalla partenza) | 4,0 km su asfalto; 0,4 km su strade trafficate; stessa via di 11,4 ore |
| Corno di Tres – traversata da Favogna di Sopra al Rifugio Sores | 12,0 km, arrivo a Rifugio Sores (6,3 km dalla partenza) | 1,8 km su asfalto; 0,5 km su strade trafficate; anello di 15,2 ore; stessa via di 8,1 ore |
| Monte Altissimo di Nago e Rifugio Damiano Chiesa | 11,3 km, arrivo a San Giacomo (1,9 km dalla partenza) | 0,7 km su strade trafficate; stessa via di 8,8 ore |
| Puez-Odle – traversata da La Villa a Longiarù | 15,5 km, arrivo a Longiarù (6,4 km dalla partenza) | anello di 11,2 ore; stessa via di 11,2 ore |
| Lastoi de Formin – traversata da Ponte Rucurto a Santa Fosca | 16,9 km, arrivo a Santa Fosca (7,0 km dalla partenza) | solo il 51% su sentieri segnati; 2,1 km su asfalto; anello di 11,9 ore; stessa via di 13,4 ore |
| Monte Mulaz – traversata da Passo Valles a Passo Rolle | 16,9 km, arrivo a Passo Rolle (4,8 km dalla partenza) | solo il 69% su sentieri segnati; anello di 16,7 ore; stessa via di 14,1 ore |
| Traversata Sarè – Pederü (Dolomiti di Fanes) | 15,6 km, arrivo a Pederü (11,0 km dalla partenza) | anello di 14,4 ore; stessa via di 9,7 ore |
| Forcella Lasté da Malga Pian Grant | 13,9 km, arrivo a Forcella Lasté (9,2 km dalla partenza) | 7,0 km su asfalto; 0,5 km di sentiero poco visibile; anello di 16,7 ore; stessa via di 9,6 ore |

### Giri della locandina che la traccia non chiude (6)

| Escursione | Traccia | Locandina |
|---|---|---|
| Giro Croda da Lago - forcella Ambrizzola- Rif Palmieri | 12,5 km, finisce a Ru Curto (3,2 km dalla partenza) | 13,0 km, 6:00 |
| Forcella Rossa da Ponte de Rucùrto, ad anello | 7,1 km, finisce a Forcella Rossa (3,8 km dalla partenza) | 800 m |
| Lagorai bivacchi Tadina Argentino | 12,6 km, finisce a Malga Primaluna di Sopra (1,6 km dalla partenza) | 12,0 km, 830 m, 6:00 |
| Anello del Sass Putia | 12,4 km, finisce a Passo Goma (3,2 km dalla partenza) | 13,0 km, 600 m, 5:00 |
| Piz Boè da Jouf de Pordoi - Passo Pordoi - Pordoijoch | 7,5 km, finisce a Rifugio Kostner (4,4 km dalla partenza) | 7,7 km, 1300 m, 8:30 |
| Rifugio Boz | 12,9 km, finisce a Malga Neva (4,2 km dalla partenza) | 650 m, 6:00 |

## Aperti

- **Le 18 traversate rimaste** sono soprattutto lunghe traversate di sezione (Puez-Odle, Monte
  Mulaz, Sarè–Pederü, Lastoi de Formin): con un ritorno a piedi supererebbero le 8 ore. Si
  potrebbero proporre come andata e ritorno fino alla meta (per esempio Passo Valles – Rifugio
  Mulaz e ritorno), che però è un'altra gita.
- **I 6 giri non chiusi** sono ricostruzioni da rivedere: la traccia non segue l'anello della
  locandina.
- Alcuni andata e ritorno sono lunghi (Vallès da Forcella Venegia 24,9 km, 7:52): il limite di 8
  ore di cammino si può abbassare.
- Un anello è scartato anche quando la parte non segnata è una strada forestale tranquilla (per
  esempio vicino a Passo Pampeago): la regola è prudente.
