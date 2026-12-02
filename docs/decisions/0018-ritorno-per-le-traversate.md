# 0018 – Ritorno alla partenza per le traversate

Data: 02/12/2026 · Stato: accettata (richiesta dell'utente: «per tutti gli itinerari individuati
come traversata vediamo se creare un ritorno per la stessa via o fare un giro ad anello. ma
controlliamo bene che sentieri stiamo utilizzando»)

## Contesto

L'app serve a scegliere l'escursione del weekend (ADR 0016): chi la usa va in auto e deve
tornare alla macchina. Delle escursioni dalle locandine, 71 hanno una traccia che finisce a più
di 500 m dalla partenza. Sono traversate vere (la sezione usa il pullman o due auto), ma anche
salite a una meta di cui la ricostruzione ha tracciato solo l'andata, e giri che la traccia non
chiude. Inoltre l'app chiamava «traversata» ogni escursione senza il tipo nella locandina.

## Decisioni

1. **Forma dalla traccia.** Traversata se l'arrivo è a più di 500 m dalla partenza; andata e
   ritorno se la seconda metà ricalca la prima (per il 70% entro 40 m); altrimenti anello. Se la
   locandina non dice il tipo, vale la forma della traccia.
2. **Tre ritorni possibili**, calcolati con GraphHopper dall'arrivo alla partenza:
   - **chiusura**: la via più breve sui sentieri, per un giro quasi chiuso (al massimo 3 km);
   - **anello**: un'altra via, che evita l'andata (tranne i primi e gli ultimi 300 m), preferisce
     i sentieri segnati, evita le strade trafficate e i tratti più difficili dell'andata;
   - **stessa via**: l'andata ripercorsa all'indietro.
3. **Controllo dei sentieri del ritorno**, sulle vie OSM davvero percorse (non su una fascia
   attorno alla linea). Un ritorno sui sentieri va bene se:
   - almeno il 75% è su sentieri segnati (relazioni escursionistiche OSM, catasto CAI);
   - l'asfalto è al massimo 1,5 km e il 20% del ritorno, le strade trafficate (statali,
     provinciali, comunali principali) al massimo 300 m;
   - non è più difficile dell'andata: la scala SAC dei sentieri non supera quella della
     difficoltà della locandina (T fino a T1, E fino a T2, EE fino a T3, EEA fino a T5) né quella
     dei sentieri dell'andata;
   - nessun sentiero è «non percorribile» o «percorribile parzialmente» nel catasto CAI
     (OSM2CAI); niente sentieri abbandonati, vietati a piedi o vie ferrate (se l'escursione non è
     EEA); al massimo 300 m di sentieri non ufficiali e 300 m poco visibili;
   - l'anello ricalca l'andata al massimo per un terzo (altrimenti è la stessa via).
4. **Scelta**, in quest'ordine:
   - la chiusura, se i suoi controlli vanno (basta metà su sentieri segnati: il resto è un
     sentiero o una forestale; l'asfalto e gli altri controlli restano), è al massimo metà
     dell'andata e il giro intero torna con i numeri della locandina (lunghezza entro il 15% o,
     se manca, tempo entro il 25%; salita entro il 25% o 150 m);
   - l'anello, se i controlli vanno e il giro sta in 8 ore di cammino (tempi CAI, soste escluse)
     e non dura più del 40% (almeno un'ora) oltre la stessa via;
   - la stessa via, se il giro sta in 8 ore;
   - **in due giorni** (richiesta dell'utente: «dire che si può dormire in rifugio con l'avviso
     che se si fa in giornata rimane molto lungo»): l'anello (se i suoi sentieri vanno) o la
     stessa via, con una notte in un rifugio sul percorso (entro 150 m dalla traccia) che divida
     il giro in due giorni di al massimo 8 ore ciascuno, non a meno di un'ora e mezza dalla
     partenza o dall'arrivo;
   - altrimenti resta una **traversata**, con i motivi.
   Se la locandina descrive un giro (tipo «anello», titolo «Giro…» o «Anello…», oppure salita e
   discesa uguali con la lunghezza della traccia, che finisce a meno di 2 km dalla partenza),
   l'anello deve tornare anche con i suoi numeri e la stessa via non vale (sarebbe un'altra
   gita): se non torna, la traccia non chiude il giro della locandina e la scheda lo dice.
5. **Giri lunghi in giornata**: oltre 7 ore di cammino (soste escluse) la scheda avvisa che in
   giornata è molto lungo e, se c'è un rifugio sul percorso, propone di dividerlo in due giorni
   dormendo lì, con i tempi dei due giorni e l'invito a verificare l'apertura e prenotare.
6. **Nella scheda**: i numeri sono del giro intero, calcolati; il ritorno è a puntini sulla
   mappa; la sezione «Il ritorno» dice che cosa ha fatto la sezione, il ritorno proposto, i
   sentieri usati (numero, nome, difficoltà CAI dei sentieri locali, catasto) e i controlli
   superati; l'ultima tappa è «Ritorno a …» e, in due giorni, il rifugio è la tappa «Notte al
   …». Nell'elenco i giri in due giorni mostrano «2 giorni» invece del tempo. Il confronto con la locandina resta sulla sola
   traversata. Le traversate rimaste hanno un avviso (servono due auto o un mezzo pubblico); il
   filtro per tipo di percorso permette di escluderle.
7. **Cache**: i ritorni calcolati stanno in `data/activities/ritorni/` (archivio privato),
   ricalcolati solo se cambia la traccia; la build li usa senza GraphHopper.

## Esito

Delle 71 traversate: 20 anelli (6 chiusure di un giro quasi chiuso), 29 andata e ritorno per la
stessa via, 6 giri in due giorni con una notte in rifugio, 9 restano traversate, 7 sono giri
della locandina che la traccia non chiude. Altri 7 giri superano le 7 ore in giornata: 3 hanno un
rifugio per dividerli ([rapporto](../../reports/ritorni/README.md)).

## Conseguenze

- Il ritorno è una proposta di Cordata, non il percorso della sezione: la scheda lo dice e
  invita a controllare carta e cartelli.
- La build delle schede chiede GraphHopper acceso solo per tracce nuove o cambiate.
- Nell'elenco, lunghezza, salita e tempo delle traversate con ritorno sono quelli del giro
  intero, non più quelli della locandina.
