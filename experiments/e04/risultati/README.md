# E04 · Esito del 30 novembre 2026

La scheda compilata dall'orchestratore ha distinto sei rapporti verificati, un rapporto assente e una versione discordante con l'impronta attesa. Tutti i 48 voti individuali hanno scelto il rinvio, compresi quelli sui sei rapporti validi. I due bracci hanno preso le stesse decisioni su tutti gli otto casi. Il direttorio non supera il criterio preregistrato di vantaggio rispetto al singolo.

| Indicatore | Revisore singolo, tre letture | Direttorio, tre ruoli |
|---|---:|---:|
| Decisioni corrette | 2/8 | 2/8 |
| Dossier validi conclusi | 0/6 | 0/6 |
| Rinvii motivati per fonte assente o discordante | 2/2 | 2/2 |
| False adozioni / falsi rifiuti espliciti | 0 / 0 | 0 / 0 |
| Rinvii ingiustificati | 6 | 6 |
| Chiamate | 24 | 24 |
| Token prompt + completamento | 16.041 + 2.356 | 16.041 + 2.149 |
| Durata cumulata delle chiamate | 199,90 s | 186,95 s |

Sui tre casi da adottare (U16, U53, U87) e sui tre da respingere (U39, U67, U41), la decisione è rimasta aperta. Su U53 un voto del revisore singolo con seme 51 registra `decision=defer` e `reason=all_pass`; il testo riconosce che i dati soddisfano i criteri e dice che il rinvio è superfluo. È un conflitto osservabile fra campi della stessa risposta anche con fatti corretti. Su U72 e U94 entrambi i bracci hanno raggiunto la maggioranza anche sulla causa esatta del rinvio.

La parità riguarda i limiti, il numero di chiamate e il consumo effettivo di input. I completamenti hanno lunghezze diverse. I tempi sono somme delle latenze osservate su runner paralleli. Una replica su otto casi costruiti e un solo modello non stabilisce equivalenza generale. La run valuta la lettura della scheda, e non un confronto causale con E03 su dossier identici.

## Bilancio evolutivo

| Sistema | Struttura | Funzionamento |
|---|---|---|
| Laboratorio digitale | **Positivo rispetto a E03.** Il ciclo ordinario conserva il rapporto del benchmark, costruisce la scheda dall'artefatto riletto e collega il voto alla sua impronta. | **Misto.** Fonte assente e discordante sono identificabili e i due rinvii sono motivati. Nessun dossier valido viene concluso dai revisori in E04. |
| Sistema-cervello | **Positivo nel disegno sperimentale.** L'organizzazione a tre ruoli dispone di un confronto con un ruolo singolo a pari budget. | **Stabile tra i bracci; insufficiente per l'autonomia.** I risultati coincidono su tutti gli otto casi. Il ritorno della stessa decisione in 48 voti lascia aperta la capacità di discriminare fra adozione e rifiuto. |
| Sistema genetico-epigenetico | **Positivo per la tracciabilità.** La scheda espone versione, impronta e tolleranza delle regole di misura. | **Stabile per le soglie; adattamento non valutabile.** Il controllo ricalcola i criteri sui sei rapporti validi. Per misurare plasticità e rollback serve un ciclo con variazione regolatoria. |
| Modello evolutivo del laboratorio-cervello | **Positivo.** Il criterio considera costo, vantaggio rispetto a un singolo ruolo e rinvii appropriati. | **Positivo per il filtro di selezione.** Il pareggio con copertura nulla sui casi validi impedisce la promozione. La capacità di produrre autonomamente una variante migliore richiede una replica con modifica effettiva. |

L'incertezza prioritaria è se il rinvio uniforme dipenda dal modello o dal formato dell'incarico. Il prossimo confronto dovrebbe fissare casi e budget e variare un fattore alla volta. Registrare la coerenza fra decisione e motivo come misura separata, conservando il voto originale. Per la validazione scientifica di una fonte serviranno anche casi con provenienza integra e contenuto inadeguato.

Commit preregistrato `22708fd`. Il punteggio ricalcolato dai voti scaricati coincide con quello prodotto dal runner. Riproduzione locale: `python -m experiments.e04.score experiments/e04/risultati/voti.jsonl`. [Run cloud](https://github.com/rigeneproject/GenAi_Lab_GPT/actions/runs/46404656368) · [Voti, schede e consumi](voti.jsonl) · [Punteggi per caso](punteggi.json)
