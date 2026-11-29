# Protocollo E01 · Robustezza del direttorio

## Domanda e confronto

Quanto pesa un giudizio estremo sulla sintesi numerica del direttorio? La baseline è la media aritmetica. Il candidato della simulazione è la mediana. Il parametro obiettivo è un centro sintetico noto, espresso su scala 0–100. I cinque centri sono 20, 35, 50, 65 e 80. Per ciascuno si valutano quattro pannelli con uguale peso: simmetrico, asimmetrico, estremo basso ed estremo alto. La metrica primaria è la media dei 20 errori assoluti (MAE). Le soglie nel benchmark sono fissate prima del voto.

## Flusso e gruppi

1. Fisica, epistemologia e informatica generano proposte separatamente. I revisori ricevono proposte altrui e registrano obiezioni controllabili.
2. Tre direttori ricevono lo stesso dossier prima del voto. La maggioranza autorizza l'intervento entro la specifica fissa E01.
3. L'implementatore scrive un'espressione, il debugger formula un rilievo e l'implementatore la corregge o conferma. Un tester distinto produce casi con valore atteso e tolleranza.
4. Il motore interpreta la DSL, confronta le misure e controlla che la soglia di maggioranza resti corretta per tutti i conteggi di voti del direttorio. Occorrono guadagno MAE di almeno 0,05, regressione massima per pannello di 1 punto, tutti i casi funzionali superati e maggioranza finale.
5. Il riepilogo atomico del ciclo conserva l'espressione attiva. Il modulo evolutivo assegna un nuovo obiettivo dopo una promozione e porta il pilota in quiescenza dopo una conferma della baseline, una richiesta di revisione o tre cicli. Un errore interrompe il pilota e richiede ispezione.

## Interfacce e persistenza

`config/genome.json` definisce organico e budget. `config/epigenome.json` inizializza la funzione attiva. `config/evolution.json` definisce obiettivo successivo e arresto. `lab/engine.py` valida i rapporti in base alla fase e registra scritture atomiche sotto lock. Ogni cartella numerata contiene coppie JSON/Markdown e un riepilogo s.json. Identificatore del ciclo e identificatore del rapporto formano la chiave archivistica. Il JSON conserva fase, autore, gruppo, disciplina, modello, ora e campi scientifici. Le immagini viaggiano solo verso identità abilitate. Le risposte del modello sono dati strutturati. La memoria dei cicli è condivisa, con accesso selettivo in scrittura tramite l'orchestratore.

La soglia di spesa è operativa in numero di richieste: 16 su 20 per ciclo e tre per agente. Modello, token e lunghezza del contesto influiscono sul costo monetario. Il limite monetario va impostato anche presso il provider. Nessuna ripetizione automatica di una chiamata dall'esito incerto. Dopo un crash il responsabile può leggere l'ultima fase persistita.

## Osservazioni locali del 29 novembre 2026

| Ciclo | Baseline | Candidato | MAE prima → dopo | Peggioramento massimo | Voto di adozione | Esito |
|---|---|---|---|---:|---:|---|
| 1 | media | mediana | 4,60 → 0,25 | 1,00 | 3/3 | promozione sperimentale |
| 2 | mediana | mediana | 0,25 → 0,25 | 0,00 | 0/3 | quiescenza |

Tre casi funzionali per ciclo, 16 rapporti per ciclo. Nel primo ciclo i cinque pannelli asimmetrici perdono un punto ciascuno. Questo costo rende visibile il compromesso accettato dal protocollo. I giudizi individuali rimangono nel verbale del direttorio. L'implementazione, il benchmark e le transizioni hanno girato realmente; gli autori dei rapporti sono fixture deterministiche. Due cicli sugli stessi dati misurano il comportamento del filtro. Generalizzazione, effetto del confronto interdisciplinare e prestazioni visive richiedono prove distinte.

## Diagnosi operativa

### Esecuzione cloud con inferenza reale

Il 29 novembre 2026 il runner ha caricato Qwen2.5-1.5B-Instruct Q4_K_M e completato 16 chiamate in 9 minuti e 47 secondi, dalla prima transizione al riepilogo. Nove identità logiche condividevano i pesi. Lo sviluppatore ha riproposto `mean(values)` anche dopo il debug. I tre casi del tester, con tolleranza di 10 punti, sono passati. Sui 20 pannelli di riferimento l'errore medio è rimasto 4,60 e il guadagno è stato zero. Tutti e tre i direttori hanno votato per l'adozione, con confidenza media dichiarata 87,78/100. Il controllo numerico ha conservato la baseline e il laboratorio è entrato in quiescenza. [Run cloud e dossier originale](https://github.com/rigeneproject/GenAi_Lab_GPT/actions/runs/46262325408)

Nel rapporto 010 lo sviluppatore ha descritto come esperienze di conferma i rapporti propositivi dei colleghi, redatti prima delle misure. Il dossier documenta un errore nel trattamento delle evidenze. La suite di regressione ora riproduce il caso di un voto unanime a favore di un candidato con guadagno nullo. Il riepilogo dei cicli futuri conta i voti di adozione privi di prova superata. La prossima ipotesi da testare è che fornire al revisore dati numerici e riferimenti tipizzati per fase riduca questi falsi positivi. Il confronto richiede gli stessi casi assegnati a modelli diversi.

Un controllo esplorativo successivo, escluso dalla selezione del candidato, mostra perché conservare il dissenso. Fissando il riferimento a 50, il pannello [48, 49, 50, 51, 100] dà errore 9,6 per la media e zero per la mediana. Sul pannello [50, 68, 69, 70, 71] quattro giudizi condividono un errore nella stessa direzione. L'errore della media sale a 15,6 e quello della mediana a 19. La singola voce vicina al riferimento contiene l'informazione più accurata. È un controesempio costruito, riproducibile con `lab.bench.aggregate`; per decidere se il problema si verifica in pratica occorrono voti indipendenti su casi con risposta nota.

Gli esperimenti precedenti hanno evidenziato convergenza precoce, fonti inventate, costi crescenti e fragilità dopo un riavvio. Qui le proposte e i voti della stessa fase sono raccolti senza mostrare i contributi precedenti della fase, il budget arresta le chiamate e il benchmark usa una verità di riferimento calcolabile. Rimangono da verificare l'indipendenza fra modelli, il recupero di un singolo ticket e la verifica delle affermazioni bibliografiche. L'assenza di miglioramento nel secondo ciclo mostra il limite delle risposte fisse. Il prossimo confronto deve usare pannelli nuovi, anche con più dissenzienti concordi.
