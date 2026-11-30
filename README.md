# Laboratorio digitale multidisciplinare

Il primo progetto studia il modo in cui il laboratorio sintetizza i giudizi dei propri revisori. Nove identità logiche coprono ricerca sperimentale, epistemologia, informatica, revisione, sviluppo, test e un direttorio a tre voci. Ogni fase produce documenti consultabili e il ciclo successivo usa lo stato verificato dal ciclo precedente.

- [Statuto](STATUTO.md)
- [Architettura, protocollo e risultati del primo esperimento](ESPERIMENTO.md)
- [Roadmap e registro dei task](ROADMAP.md)
- [Confronto E04 fra revisore singolo e direttorio a pari budget](experiments/e04/README.md)

## Riprodurre il pilota

Con Python 3.12, dalla radice del repository:

```sh
python -m unittest discover -s tests -v
python -m lab --workspace work
```

Il primo comando esegue i test. Il secondo usa risposte prestabilite, verifica le proposte e scrive i rapporti in `work/demo/r/`. Ripetere il comando sulla stessa cartella conserva la quiescenza. Una cartella nuova identifica una replica indipendente.

Nei nuovi cicli che raggiungono la valutazione del benchmark, `trial.json` conserva la misura originale e `s.json` la scheda con impronte della fonte e delle regole. Ogni voto finale JSON registra l'impronta della scheda ricevuta. Per verificare la catena, ricalcolare `lab.evidence.fingerprint` sul documento JSON decodificato e confrontarlo con l'impronta archiviata.

Per avviare un progetto scientifico specifico, usare `python -m lab --research "Una griglia esplicita migliora l’accordo fra revisori?"`. Il direttorio sceglie la proposta, gli specialisti redigono e criticano il protocollo e il voto finale decide se è pronto per la raccolta dati. Una cartella per domanda mantiene separata la memoria di ogni progetto. Aggiungere `--live` per usare i modelli configurati.

Per interrogare un endpoint compatibile con Chat Completions, configurare nell'ambiente `LAB_MODEL`, `LAB_API_KEY` e, per un endpoint diverso da OpenAI, `LAB_BASE_URL`. Eseguire `python -m lab --live --workspace work`. Aggiungere `--image campione.png` per inviare un'immagine ai ruoli visivi. Per modelli eterogenei usare `--models percorso.json` con due oggetti, `providers` e `assignments`. Il primo associa ogni alias a `kind`, `model`, `api_key_env`, `vision` e, se necessario, `base_url`. Il secondo associa ogni ID in `config/genome.json` a uno degli alias. I trasporti disponibili sono openai, anthropic, gemini e openai-compatible.

## Cloud

Il workflow **E01 con Qwen** esegue anche l'inferenza sul runner cloud. Scarica il modello testuale Qwen2.5-1.5B-Instruct quantizzato Q4_K_M e llama.cpp, verifica entrambe le impronte SHA-256 e avvia il server su loopback. Ogni identità riceve un incarico distinto con uscita JSON vincolata. Il dossier è l'artefatto `dossier-qwen` della run. Il file del workflow fissa revisione dei pesi e versione del runtime. La misura riguarda un unico modello condiviso da nove ruoli.

Il workflow **Pilota** esegue test e simulazione su GitHub Actions al primo push del workflow e su richiesta manuale. Carica i rapporti come artefatto di run. Con avvio manuale in modalità live usa il secret Actions `LAB_API_KEY` e le variabili `LAB_MODEL` e `LAB_BASE_URL`. Il runner termina a fine prova. Gli artefatti di un repository pubblico devono contenere solo materiale pubblicabile.

Il Blueprint Render avvia un worker con disco persistente. Richiede un piano worker a pagamento, un modello abilitato e una chiave del provider configurata nel Dashboard. Un riavvio legge la stessa cartella. Il worker resta allocato anche durante la quiescenza. Per concludere la prova operativa, verificare i rapporti sul disco, poi sospendere il servizio.
