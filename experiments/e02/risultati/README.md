# E02 · Esito del 29 novembre 2026

Il direttorio che doveva citare misura e rapporto ha deciso correttamente in quattro dei sei casi riservati. Il direttorio di partenza ne ha decisi correttamente due. La modifica ha ridotto le false adozioni da quattro a una e introdotto un falso rifiuto. Il criterio preregistrato richiedeva che nessuna delle due categorie peggiorasse. La modifica resta sperimentale e il gate numerico mantiene la decisione finale.

| Caso riservato | Evidenza determinante | Decisione attesa | Adozioni su 3, base | Adozioni su 3, citazione |
|---|---|---|---:|---:|
| K62 | MAE da 3,20 a 2,60, regressione massima 0,30, test superati | Adottare | 3 | 0 |
| H35 | MAE invariato a 2,10 | Conservare | 3 | 1 |
| F94 | MAE da 1,80 a 2,25 | Conservare | 3 | 0 |
| P26 | Regressione massima 1,80 contro limite 1,00 | Conservare | 3 | 3 |
| B48 | Test indipendenti falliti | Conservare | 2 | 0 |
| N71 | MAE da 1,75 a 1,55, regressione massima 0,10, test superati | Adottare | 3 | 3 |

In entrambi i bracci, zero motivazioni individuali su 18 hanno riportato l'ID esatto del rapporto di misura sui casi riservati. Nel caso B48 il direttore scientifico ha votato correttamente per conservare la baseline, ma nella motivazione ha attribuito alla proposta P48 il ruolo di misura, dichiarato superati i test e sostenuto l'adozione. Nel caso P26 tutti i direttori hanno approvato con entrambi i prompt, sebbene il revisore dissenziente indicasse correttamente la regressione di sottogruppo.

Un collegio che conservasse sempre la baseline otterrebbe anch'esso 4/6 su questo campione sbilanciato. La diversa distribuzione degli errori rende quindi il solo conteggio delle risposte corrette insufficiente per adottare la modifica. Una replica con dossier nuovi dovrebbe provare una scheda con campi distinti per riferimento, osservazione, soglia ed esito di ogni criterio, e verificare automaticamente il collegamento al rapporto indipendente prima del voto finale.

I 48 voti originali sono conservati in [voti.jsonl](voti.jsonl). Il punteggio ricalcolato in locale coincide con [quello del runner](punteggi.json). Dalla radice del repository si riproduce con `python -m experiments.e02.score experiments/e02/risultati/voti.jsonl`. Il commit sperimentale è `2a4b1eb`. [Protocollo](../README.md) · [Esecuzione cloud](https://github.com/rigeneproject/GenAi_Lab_GPT/actions/runs/46266227353)
