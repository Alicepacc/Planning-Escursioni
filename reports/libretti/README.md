# Percorsi proposti dai libretti delle sezioni (ADR 0017)

Data: 01/12/2026, aggiornato il 02/12/2026. Decisioni: [ADR 0017](../../docs/decisions/0017-scheda-percorso-e-libretti.md).

I libretti annuali delle sezioni dicono **dove** le sezioni vanno, ma una voce è una riga
(data, meta, a volte dislivello e difficoltà): troppo poco per ricostruire la traccia della
gita. Prima davano 36 escursioni. Ora da ogni meta Cordata costruisce un **percorso
proposto** sui sentieri del catasto e lo controlla con i dati dei libretti.

## Come

1. **Libretti**: dei 298 documenti classificati «programma», 144 sono libretti veri (almeno 8
   date e 5 difficoltà nel testo); gli altri sono notiziari, corsi, progetti.
2. **Mete**: vicino a ogni data si cercano i nomi dei luoghi della zona che possono essere una
   meta (cime, rifugi, bivacchi, laghi, forcelle, ghiacciai: 8.900 nomi dalla carta, senza i
   nomi ambigui e quelli generici come «Il Passo»). Un passo stradale è una partenza, non una
   meta. Nella voce si leggono dislivello, difficoltà, quota e partenza («da Passo Val Cion»).
3. **Una meta, una proposta**: 1.637 voci, 523 mete; 160 hanno almeno un dislivello.
4. **Percorso**: dalla partenza dei libretti o, se non c'è, dal parcheggio più vicino in ogni
   direzione e dai passi stradali entro 9 km, si calcola il percorso fino alla meta e si
   sceglie quello col dislivello più vicino ai libretti. Si scarta un percorso che gira largo
   (più di 2,5 volte la linea d'aria) o che non parte dalla partenza scelta. Andata e ritorno.
5. **Punteggio** (da 80 si pubblica): salita del percorso contro quella dei libretti (45%),
   quota della meta se scritta (15%), difficoltà dei sentieri contro quella dei libretti (20%),
   numero di libretti che la propongono (20%).

| Esito | Mete |
|---|---|
| Pubblicabili (da 80) | 61 |
| Sotto soglia | 69 |
| Nessun percorso possibile | 32 |
| Senza dislivello nei libretti | 361 |

Nell'app: **56 percorsi proposti** (5 cadono fuori zona); con le altre, **245 escursioni**
(227 nell'elenco, i doppioni dello stesso giro sono uniti e la traccia di una locandina resta
davanti al percorso proposto).

Il numero di libretti che propongono una meta conta i libretti diversi (sezione e anno), non i
file: alcune sezioni hanno caricato lo stesso libretto più volte (Appiano 2025 tre volte, Asiago
2024 due). Contando i file, tre mete superavano 80 senza averne diritto (Casera Girolda,
Monte Cornor, Forcella Pianezze). L'elenco dei 100 libretti usati, con il link agli originali, è
in [`libretti-usati.md`](libretti-usati.md).

## Controllo a campione

- `campione-1.jpg` (prima dei controlli sul giro largo): 10 su 12 plausibili; dubbi Monte
  Seródoli (9 km per una cima vicina, per fare dislivello) e Cima Carega (la traccia non parte
  dal Passo delle Losche). Da qui i due controlli nuovi.
- `campione-2.jpg` (dopo): 11 su 12 plausibili, molti sono i classici (Monte Specie da
  Carbonin, Cima de Pian da Pecol, Monte Zugna da Passo Buole); il più debole è il Rifugio Croda
  da Lago da Acquabona, giusto ma lungo (80 esatto).

## Nell'app

«Percorso proposto» nell'elenco e nella scheda, con **Perché lo proponiamo** («Le sezioni ci
vanno spesso: 49 proposte dal 2018 al 2026 in 15 sezioni… In salita: 1100 m secondo i libretti,
1066 m sul percorso») e i link ai libretti. Comando: `python -m cordata_ingest.activities
libretti`.

## Aperti

- 361 mete senza dislivello nei libretti: con la quota della meta e la difficoltà si potrebbe
  proporre un percorso, ma il controllo sarebbe più debole.
- La partenza scelta per dislivello non è sempre la classica (Baita Segantini da Passo Valles
  invece che da Passo Rolle): giusta ma non la più comune.
