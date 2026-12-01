# 0017 – Scheda con mappa e profilo, vista percorso, preferiti; percorsi proposti dai libretti

Data: 01/12/2026 · Stato: accettata (scelte dell'utente a risposta multipla)

## Contesto

Con l'ADR 0016 l'app serve a scegliere l'escursione del weekend (189 escursioni in Alto Adige,
Trentino e Bellunese). L'utente segnala che nella scheda **mappa e profilo altimetrico non si
vedono insieme**: su iPhone la mappa occupa i primi 290 px, il profilo comincia a 1.030 px,
dopo titolo, sintesi, «Perché ci fidiamo» e provenienza.

I libretti annuali delle sezioni (298 documenti, 1.433 voci lette) danno oggi solo 36
escursioni: una voce è una riga (meta, data, difficoltà, a volte dislivello), troppo poco per
ricostruire la traccia della gita e confrontarla.

## Decisioni

### Esperienza

1. **Mappa e profilo insieme.** In alto nella scheda la mappa con, subito sotto, una striscia
   del profilo collegata: toccando o trascinando sul profilo il punto si muove sulla mappa.
   Toccando la mappa si apre la **vista percorso** a tutto schermo: mappa, profilo fisso in
   basso, tappe.
2. **Scheda riordinata** per decidere: titolo e numeri, mappa e profilo, stagione e periodo,
   tappe, attrezzatura e condizioni, come arrivare; in fondo perché ci fidiamo della traccia,
   il confronto con la locandina e da dove viene.
3. **Anteprima in Mappa**: toccando un segnaposto compare una schedina (titolo, numeri, forma
   del giro) senza lasciare la mappa.
4. **Salvate e fatte**, nel telefono (nessun account): un elenco nel profilo.
5. **Dove sono sulla traccia**, nella vista percorso: la posizione si aggancia alla traccia e
   si vede sulla mappa e sul profilo, con quanto manca alla meta (distanza e salita). La
   posizione resta nel telefono.

### Libretti

6. **Percorso proposto.** Da ogni voce di libretto nella zona si prende la meta (e la partenza,
   se la voce la dice) e si costruisce il percorso sui sentieri del catasto CAI, da un punto di
   partenza raggiungibile (parcheggio, paese, passo, rifugio servito), scegliendo quello che
   torna meglio con dislivello, difficoltà e quota della voce. Si pubblica da 80 di
   affidabilità, come le altre, ma come **percorso proposto**: la scheda dice che è un
   percorso costruito da Cordata per la meta della sezione, non la traccia della gita.
   Il punteggio dei percorsi proposti ha parti proprie, perché non c'è una traccia della gita
   da confrontare: dislivello del percorso contro quello dei libretti (45%: pieno entro il 10%,
   zero oltre il 30%), quota della meta se il libretto la scrive (15%), difficoltà dei
   sentieri percorsi rispetto a quella dei libretti (20%), numero di libretti che propongono la
   meta (20%: una proposta vale metà, tre o più valgono pieno). Nei doppioni la traccia di una
   locandina resta davanti al percorso proposto.
7. **Tutti i libretti già scaricati**, tenendo solo le gite nella zona: le mete si ripetono
   negli anni e più libretti danno più conferme. Prima si separano i libretti veri dagli
   altri documenti classificati «programma» (notiziari, corsi, progetti) e si leggono anche
   le impaginazioni a due colonne e a tabella.

## Conseguenze

- La scheda cambia ordine: chi cerca la provenienza la trova in fondo.
- Salvate, fatte e posizione restano nel telefono; cambiando telefono si perdono (nessun
  account, come prima).
- Un percorso proposto è un'informazione più debole di una traccia ricostruita dalla locandina:
  si distingue nell'elenco e nella scheda, e il punteggio lo tiene fuori quando i numeri della
  voce non tornano.
