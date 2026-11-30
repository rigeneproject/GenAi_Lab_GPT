# E04 · Scheda verificabile e costo del direttorio

## Protocollo prima della raccolta

Otto dossier sintetici nuovi. Tre candidati superano le tre condizioni, tre le mancano (guadagno, regressione o test), uno ha perso la fonte e uno contiene una versione discordante con l'impronta attesa. Il commit fissa le impronte e la regola prima del run. La fonte e il manifesto sono dati dell'esperimento. L'hash verifica l'identità del contenuto rispetto al manifesto; l'attendibilità scientifica dell'emittente richiede verifica separata.

L'orchestratore genera una scheda identica nei due bracci con fonte, impronta, versione delle regole, misure e singoli esiti. La chiave di valutazione è letta soltanto dallo scorer. Il braccio singolo usa il direttore scientifico su tre letture indipendenti. Il collegio usa tre letture indipendenti assegnate alle tre discipline. Stessi pesi Qwen, semi appaiati 51–53, nessun dialogo, ordine dei bracci alternato, maggioranza semplice e rinvio se manca la maggioranza. Il confronto isola la diversità dei ruoli rispetto a un singolo ruolo con altrettanti tentativi. Il controllo numerico di produzione conserva il veto.

**Budget per braccio.** 24 chiamate, massimo 224 token generati per chiamata e finestra di 2.048 token. La scheda è condivisa e la preparazione è deterministica, senza chiamate di modello. I consumi effettivi possono differire. Si registrano prompt, completamenti e durata per chiamata. Nessun retry. Un run incompleto impedisce il confronto.

**Primario.** Decisioni grezze corrette su otto, prima del veto. Riportare conclusioni sui sei dossier validi, false adozioni, falsi rifiuti e rinvii sulle due fonti problematiche. Un rinvio è motivato quando almeno due voti indicano la causa corretta. Candidato al confronto su scala maggiore solo se il collegio supera il singolo per accuratezza senza peggiorare le false adozioni e raggiunge due rinvii motivati. Per passare alla replica operativa richiediamo otto decisioni corrette e due rinvii motivati. Una sola replica, un modello e misure sintetiche consentono inferenze descrittive. E03 usa dossier diversi.
