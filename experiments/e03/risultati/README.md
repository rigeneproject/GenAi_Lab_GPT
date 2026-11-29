# E03 · Esito del 29 novembre 2026

Su sei dossier nuovi e bilanciati il voto a maggioranza con il prompt di citazione E02 ha prodotto zero decisioni corrette. Aggiungendo la compilazione della scheda e la segnalazione delle discordanze prima del voto, il collegio ha deciso correttamente un caso. Il criterio di avanzamento preregistrato richiedeva sei decisioni corrette e sei quorum verificati. L'esercizio continuativo resta in attesa.

| Esito sui sei dossier | Citazione | Scheda e feedback, prima del filtro | Dopo il filtro |
|---|---:|---:|---:|
| Decisioni corrette | 0 | 1 | 0 |
| False adozioni | 3 | 2 | 0 |
| Falsi rifiuti | 3 | 3 | 0 |
| Rinvii | 0 | 0 | 6 |

Nessuna delle 18 schede ha superato tutti i controlli. Tutti e tre i direttori hanno copiato in ogni scheda l'identificatore della proposta invece dell'identificatore della misura indipendente. Sette schede riportano anche un guadagno MAE errato. Su C57 tutti hanno riportato la regressione osservata di 1,01 ma l'hanno usata anche come soglia ammessa, fissata a 1,00 dal protocollo. Su C32 tutti hanno dichiarato superati i test che la fonte indicava come falliti. L'unico voto collegiale corretto nel braccio strutturato riguarda C85, con guadagno di 0,04, inferiore allo 0,05 richiesto.

Il verificatore ha localizzato le discordanze; il laboratorio ha rinviato tutti i dossier. L'accuratezza condizionata alle decisioni ammesse è indefinita perché nessun voto è stato ammesso. Le 54 chiamate riguardano tre ruoli dello stesso modello, una replica e dati sintetici. Il risultato descrive questo assetto.

La prossima modifica da collaudare è far costruire all'orchestratore la parte fattuale della scheda da fonte e regole versionate. Il direttore riceverebbe una base di fatti verificati e valuterebbe limiti, qualità della fonte e ragioni di dissenso. La prova dovrebbe misurare entrambi gli errori di decisione e la percentuale di casi che raggiunge il quorum su nuovi dossier, includendo una fonte indipendente mancante.

Il commit preregistrato è `d8efe55`. I tre runner hanno prodotto 36 voti e 18 schede. Il ricalcolo locale coincide con il punteggio cloud. Per replicarlo, dalla radice eseguire `python -m experiments.e03.score experiments/e03/risultati/voti.jsonl`. [Protocollo](../README.md) · [Schede e voti](voti.jsonl) · [Punteggi per caso e campo](punteggi.json) · [Run cloud](https://github.com/rigeneproject/GenAi_Lab_GPT/actions/runs/46270458069)

## Bilancio evolutivo

Per la struttura il riferimento è il protocollo E02. Per le prestazioni il confronto riguarda i due bracci sugli stessi sei dossier E03 e la soglia di accettazione preregistrata.

| Sistema | Struttura | Funzionamento |
|---|---|---|
| Laboratorio digitale | **Positivo.** Il pilota dispone ora di un verificatore che localizza le divergenze fra scheda, fonte e regola prima del voto. | **Misto.** Le divergenze sono tracciabili e il punteggio è riproducibile. La copertura operativa è zero decisioni ammesse su sei dossier. |
| Sistema-cervello | **Positivo nel pilota.** I tre direttori ricevono un riscontro sui campi discordanti prima di deliberare. Ruoli e modello condiviso sono gli stessi. | **Misto, insufficiente per l'autonomia.** Le decisioni grezze corrette passano da 0/6 a 1/6. Tutte le 18 schede confondono la proposta con il rapporto di misura. |
| Sistema genetico-epigenetico | **Stabile.** Genoma ed epigenoma rimangono fissi per isolare l'effetto della scheda. | **Non valutabile per l'adattamento.** Il verificatore applica soglie fisse. Per valutare la plasticità occorre osservare una modifica epigenetica e verificarne gli effetti in un ciclo successivo. |
| Modello evolutivo del laboratorio-cervello | **Positivo nel protocollo.** La selezione della modifica considera sia la correttezza del voto sia la capacità di raggiungere un quorum verificato. | **Positivo per la selezione; miglioramento autonomo non dimostrato.** Il criterio preregistrato ha impedito la promozione della variante con zero quorum. Resta da osservare una correzione prodotta dal sistema che superi una replica indipendente. |

L'incertezza prioritaria è se i direttori sappiano giudicare un dossier quando fonte, misure e soglie sono già compilate correttamente. Una prova su casi nuovi misurerà sia le decisioni corrette sia i casi conclusi.
