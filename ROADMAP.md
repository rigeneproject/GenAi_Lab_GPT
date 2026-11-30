# Roadmap e task sequenziali

| Ordine | Task | Criterio di uscita | Stato |
|---|---|---|---|
| 1 | Censire il codice iniziale e costituire il repository | Baseline di 19 test, statuto e protocollo presenti | Completato |
| 2 | Collegare regole, ruoli e memoria | Genoma caricato, tre direttori, sviluppo e test separati | Completato |
| 3 | Simulare E01 e il ciclo successivo | Confronto numerico, rapporti individuali, arresto riproducibile | Completato in locale |
| 4 | Ripetere su runner cloud pulito | Run verde con rapporti scaricabili | Completato con [due cicli e 32 rapporti](https://github.com/rigeneproject/GenAi_Lab_GPT/actions/runs/46262182864) |
| 5a | Eseguire E01 con inferenza reale | Rapporti con ID di modello e decisione confrontabile con le misure | Completato con Qwen su runner cloud, 16 rapporti e promozione bloccata |
| 5b | Collaudare la continuità su disco persistente | Rapporti disponibili e assenza di duplicati dopo riavvio del servizio | Blueprint Render predisposto, prova su servizio persistente aperta |
| 6 | Misurare il contributo di agenti e modelli | Confronto cieco con singolo modello, pannelli tenuti da parte, almeno tre repliche per condizione | Baseline monomodello disponibile |
| 7 | Estendere l'evoluzione | Registro difetti con gravità e prova di chiusura, una mutazione alla volta, finestra di osservazione e rollback | Da sperimentare |
| 8 | Estendere la ricerca multimodale | Immagini annotate con consenso, misure su casi nascosti e dossier riproducibile | Da sperimentare |

## Questioni aperte dalle simulazioni

Il [confronto E04 a pari budget](experiments/e04/risultati/README.md) ha completato la prima replica monomodello con singolo e direttorio. Entrambi hanno rinviato tutti gli otto casi, inclusi i sei con fonte valida. Restano aperti la discriminazione adozione/rifiuto, le repliche indipendenti e il confronto fra modelli.

Il [test E03 sulla scheda strutturata](experiments/e03/risultati/README.md) ha rilevato riferimenti errati in 18 schede su 18 e ha rinviato tutti i sei dossier. Il prossimo collaudo riguarda la compilazione deterministica delle misure e delle soglie e la capacità dei revisori di motivare una decisione o un rinvio sulla base di quei dati.

Il [test E02 sulla revisione cieca](experiments/e02/risultati/README.md) è concluso. Il prompt con obbligo di citazione ha introdotto un falso rifiuto e nessun direttore ha citato correttamente la misura sui casi riservati. Prima dell'esercizio continuativo rimane da collaudare la verifica strutturata delle prove su un nuovo campione.

- **Fonti.** Verificare esistenza, passaggio citato e sostegno effettivo della tesi. Collaudare il verificatore con una fonte inventata e una fonte reale ma irrilevante.
- **Memoria.** Misurare token letti e richiamo delle obiezioni rispetto alla lettura integrale. Provare dipendenze esplicite e un rapporto di un'altra disciplina. Rifiutare riferimenti mancanti o circolari.
- **Robustezza cloud.** Iniettare un arresto fra registrazione della richiesta e ricezione della risposta. Prima del replay automatico dimostrare deduplicazione e contabilizzazione conservativa dei costi.
- **Governance.** Provare una RFC con due revisori firmatari, un'idea minoritaria in quarantena e una mutazione del genoma con doppia approvazione. Registrare le motivazioni della decisione.
- **Capacità emergenti.** Preregistrare compiti mai visti e baseline a parità di costo. Misurare rilevazione e correzione dei difetti con gravità, numero di nuovi difetti, riproducibilità e costo. I casi senza errori osservati richiedono una categoria distinta nel calcolo del tasso.
