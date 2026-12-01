# 0016 – L'escursione del weekend: zona per luogo, titoli chiari, tappe, stagioni e quota

Data: 01/12/2026 · Stato: accettata (richiesta dell'utente e scelte a risposta multipla)

## Contesto

Dopo il catalogo a lotti (ADR 0015) l'app ha 228 escursioni da 80% di affidabilità in su,
dalle locandine e dai libretti delle sezioni CAI e SAT. L'utente chiarisce lo scopo: non una
raccolta delle proposte di tutte le sezioni, ma **un elenco mirato di escursioni da fare in
Alto Adige e nelle Dolomiti**. «Se nel weekend non so cosa fare, apro l'app, guardo la mappa,
imposto qualche filtro e scelgo l'attività che mi ispira.»

Dove si trovano le 228 escursioni (metà della traccia, confini provinciali OSM): Trentino 86,
Bellunese 79, Alto Adige 36, Prealpi venete (Vicenza, Treviso, Verona) 27. Quelle proposte da
CAI Alto Adige o SAT sono solo 58: le sezioni venete propongono molte gite proprio in
Dolomiti e in Alto Adige.

## Decisioni

1. **Zona per luogo: Alto Adige, Trentino e provincia di Belluno.** Conta dove si trova
   l'escursione (almeno metà della traccia dentro le tre province), non chi l'ha proposta.
   Escono le Prealpi venete (Asiago, Grappa, Lessinia, Cansiglio, Piccole Dolomiti). Il
   confine sostituisce quello dell'ADR 0015 per l'app e per il catalogo.
2. **Il CAI resta nei crediti, non nell'interfaccia.** Niente filtro per sezione; la scheda
   collega la locandina originale e la pagina Fonti e licenze dà tutti i crediti, ma il nome
   della sezione non compare dove non serve a scegliere l'escursione.
3. **Titoli chiari.** Il titolo dice dove si va: la meta (e, se serve, la partenza o «anello»).
   Titoli vaghi o da evento («Domenica 15 marzo 2026», «Escursione invernale», «Gita sociale –
   Carega», «Marronata sezionale») si sostituiscono con un titolo costruito dal percorso; il
   titolo della locandina resta come riga piccola nella scheda.
4. **Tappe numerate verificate.** Le tappe della scheda (i luoghi lungo il percorso, 1, 2,
   3…) si confrontano con la traccia: una tappa lontana dalla traccia è un luogo trovato male
   e si corregge o si toglie; la partenza prende il nome del luogo vicino all'inizio della
   traccia. Le correzioni dubbie passano da una pagina di revisione.
5. **Stagioni e quota.** Filtri e scorciatoie per **ciaspolate** (inverno), **foliage**
   (autunno), **fioriture** (giugno-luglio) e **laghi alpini** (estate), dedotti da tipo di
   gita, mese in cui la sezione l'ha proposta, quota e luoghi lungo il percorso (approssimati,
   e detti tali). **Filtro per quota massima** (per esempio sopra i 2000, 2500, 3000 m).
6. **Libretti annuali**: restano una fonte di spunti, non un calendario delle sezioni; la
   revisione delle tracce incerte si fa dopo questi cambiamenti.

## Conseguenze

- Il numero di escursioni nell'app scende (circa 200) e si alza la qualità della zona.
- Il catalogo continua a elaborare tutte le locandine: quelle fuori zona restano nei record
  privati con esito «fuori area».
- Le date delle gite passate perdono peso: l'escursione è un itinerario, la data resta solo
  come provenienza.
