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
