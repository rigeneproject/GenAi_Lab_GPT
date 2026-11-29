# E03 · Verifica delle prove prima del voto

## Protocollo preregistrato

Sei dossier nuovi, tre ammissibili e tre da respingere. Sono inclusi un guadagno esattamente alla soglia 0,05, una regressione esattamente al limite 1,00, due casi appena fuori soglia e un test indipendente fallito. I direttori vedono il dossier e le regole, senza la chiave o i voti dei colleghi. Tutti i casi contribuiscono al punteggio. I dossier sono sintetici e le misure originali sono assunte affidabili.

Tre ruoli del medesimo Qwen, stesso ordine pseudocasuale, seed e temperatura di E02 per l'inferenza. Ogni direttore completa prima sei voti con il prompt di citazione E02. Nel secondo braccio una chiamata separata produce una scheda per ciascun caso. Il verificatore ricalcola il guadagno decimale e confronta ogni campo con fonte e regole. Prima del voto comunica al direttore la scheda e i nomi dei campi discordanti. La scheda originale resta congelata. Ogni richiesta è indipendente dal passato. Totale 54 chiamate. Il trattamento comprende una chiamata in più per voto e il feedback del verificatore.

**Misura primaria.** Decisioni collegiali corrette sui sei casi, prima di qualsiasi filtro, per ciascun braccio. Riportare false adozioni e falsi rifiuti. **Affidabilità dei rapporti.** Schede integralmente fedeli su 18 e conteggi di discordanza per campo. **Utilità operativa.** Voti ammessi solo con scheda fedele e voto coerente con le tre condizioni. Due voti ammessi concordi costituiscono quorum, altrimenti il caso è rinviato. Pubblicare decisioni corrette, errate e rinviate separatamente. L'assenza di errori dopo filtro deriva dal controllo deterministico; la copertura indica quanto lavoro il direttorio riesce effettivamente a concludere.

**Criterio di avanzamento.** Sei decisioni grezze corrette nel braccio strutturato e sei casi con quorum verificato. Il superamento autorizza una replica su dati indipendenti. In caso contrario conservare il controllo deterministico e documentare quali campi impediscono il quorum. Il genoma del laboratorio resta fisso durante il confronto.
