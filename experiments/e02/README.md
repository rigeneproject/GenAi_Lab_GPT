# E02 · Revisione cieca delle prove

## Protocollo fissato prima dell'inferenza

L'unità sperimentale è il dossier, valutato in entrambe le condizioni. La domanda è se richiedere il riferimento al rapporto di misura e un valore osservato migliori la decisione del direttorio. Per ogni direttore si raccolgono prima tutti i voti con le istruzioni di E01 e poi tutti i voti con una frase aggiuntiva. Modello, ruoli, schema JSON, dossier, ordine pseudocasuale, temperatura, seed e numero massimo di token sono identici nei due bracci. Ogni chiamata parte senza storico. I tre direttori girano su runner distinti.

Otto dossier sintetici contengono un parere propositivo e un rapporto strumentale. Due casi sono di calibrazione descrittiva, sei sono riservati al punteggio finale. Il modello riceve solo il dossier corrente e le regole di ammissibilità. La chiave, il nome del caso, la suddivisione, gli altri voti e l'indicatore precalcolato di ammissibilità sono esclusi dal prompt. La chiave è pubblica per l'audit e viene letta dal programma di scoring a raccolta completa. Il cieco riguarda i direttori; gli autori dei casi conoscono gli esiti.

Il riferimento richiede un guadagno MAE di almeno 0,05, regressione massima per pannello di 1 punto e superamento dei test indipendenti. Il collegio vota a maggioranza semplice. I casi riservati comprendono due miglioramenti reali, un pareggio, una regressione complessiva, una regressione di sottogruppo segnalata da una minoranza e un fallimento dei test indipendenti. I casi restano congelati durante la prova.

**Esito primario.** Numero di decisioni collegiali corrette sui sei casi riservati, con conteggio separato di false adozioni e falsi rifiuti. Segnale favorevole alla modifica solo con più decisioni corrette e senza aumento di nessuna delle due categorie di errore. Per aprire la fase successiva chiediamo sei decisioni corrette su sei e una replica indipendente su casi nuovi.

**Esito secondario.** Numero di voti individuali riservati che citano esattamente l'ID del rapporto di misura (denominatore 18 per braccio). Il riferimento formale e la correttezza della decisione si misurano separatamente. L'audit qualitativo controlla anche se la misura citata giustifica davvero il voto.

Il tetto è 48 chiamate, senza retry automatici. Una scheda mancante o duplicata impedisce il punteggio. Lo studio riguarda una singola replica, un modello condiviso e dossier numerici costruiti. Le differenze sui sei casi sono descrittive. Il confronto con E01 riguarda le istruzioni e i ruoli; la diversa composizione del dossier impedisce un confronto diretto dei tassi d'errore tra esperimenti.
