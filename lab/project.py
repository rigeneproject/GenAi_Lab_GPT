"""Sviluppo e revisione di un protocollo di ricerca scelto dalla direzione."""

from .bench import aggregate


def _form(*fields, decisions=()):
    properties = {
        key: {"type": "string", "minLength": 1, "maxLength": 1200}
        for key in fields
    }
    if decisions:
        properties["decision"] = {"type": "string", "enum": list(decisions)}
    return {
        "type": "object", "properties": properties, "required": list(properties),
        "additionalProperties": False,
    }


_PLAN = _form("question", "hypothesis", "alternative", "method", "evidence",
              "success_criterion", "software_need", "next_step")
_AUDIT = _form("confound", "correction", "missing_evidence")
_TEST = _form("observable", "procedure", "acceptance", "failure")
_BOARD = _form("rationale", "condition", decisions=("ready", "revise"))


def develop(agent_call, agents, objective, baseline="mean(values)"):
    """Prepara un dossier, conserva le obiezioni e sottopone il piano corretto al voto."""
    def collect(role_phase, phase, instructions, schema, context):
        return [
            {"agent": agent["id"], "content": agent_call(agent, phase, instructions, schema, context)}
            for agent in agents if role_phase in agent["phases"]
        ]

    plans = collect("implement", "design",
                    "Trasforma la proposta prescelta in un piano operativo. Identifica la domanda, "
                    "un'ipotesi alternativa, le evidenze disponibili e il prossimo passo. "
                    "Giustifica la necessità di software prima di proporre di costruirlo. "
                    "Usa il dossier del ciclo precedente per far avanzare il progetto.",
                    _PLAN, {})
    audits = collect("debug", "audit",
                     "Individua una minaccia concreta alla validità della bozza, una correzione "
                     "attuabile e l'evidenza che occorre raccogliere.", _AUDIT, {"drafts": plans})
    tests = collect("test", "protocol",
                    "Definisci una misura osservabile, un controllo riproducibile e i criteri di "
                    "accettazione e fallimento. Segnala quali dati vanno ancora raccolti.",
                    _TEST, {"drafts": plans, "audits": audits})
    revised = collect("implement", "revise_plan",
                      "Riscrivi il piano incorporando le correzioni e i controlli dei colleghi. "
                      "Dichiara limiti, materiali disponibili e azione sperimentale successiva.",
                      _PLAN, {"drafts": plans, "audits": audits, "protocols": tests})
    votes = collect("evaluate", "project_board",
                    "Valuta la versione revisionata rispetto agli obiettivi e ai controlli. "
                    "Vota ready solo se lo studio può essere avviato. Registra la condizione "
                    "che imporrebbe una revisione. Un piano pronto indica un esperimento da svolgere.",
                    _BOARD, {"revised_plans": revised, "protocols": tests, "audits": audits})
    if not all((plans, audits, tests, revised, votes)):
        raise ValueError("Il progetto richiede incarichi di sviluppo, revisione, test e direzione.")
    preferences = [int(vote["content"]["decision"] == "ready") for vote in votes]
    consensus = aggregate(baseline, preferences)
    ready = sum(preferences) > len(preferences) / 2 and consensus > 0.5
    return {
        "objective": objective, "decision": "ready" if ready else "revise",
        "reason": (f"{sum(preferences)}/{len(votes)} direttori ritengono avviabile il protocollo. "
                   "Le motivazioni e le condizioni sono nei verbali individuali."),
        "stage": "protocollo di ricerca", "plans": revised, "audits": audits,
        "test_protocols": tests, "board": votes, "consensus": consensus,
    }


DEMO_QUESTION = "Una griglia esplicita migliora l’accordo fra revisori?"


def demo_reply(agent, task):
    """Simulazione di stesura del protocollo. Non osserva dati né interroga modelli."""
    phase, ctx = task["phase"], task["context"]
    objective = task["objective"]
    angle = agent.get("discipline", "Metodologia")
    example = objective.strip() == DEMO_QUESTION
    if phase == "proposal":
        return {
            "claim": (f"Una griglia ancorata a esempi osservabili potrebbe ridurre le divergenze. "
                      f"Il contributo considera la disciplina {angle}.") if example else
                     f"Per studiare «{objective}» occorre definire un confronto dal punto di vista di {angle}.",
            "prediction": ("Con la griglia diminuirà lo scarto assoluto fra giudizi indipendenti."
                           if example else "La previsione quantitativa va definita con conoscenze del dominio."),
            "limitation": "La simulazione dimostrativa non raccoglie dati e non interpreta gli allegati.",
            "experiment": ("Assegnare gli elaborati a due condizioni controbilanciate e confrontare gli scarti."
                           if example else "Individuare un esito osservabile, una condizione di confronto e una misura."),
        }
    if phase == "review":
        return {"target": ctx["target"], "assessment": f"Esame della controllabilità dal punto di vista di {angle}.",
                "objection": "L’ordine di esposizione può influenzare le misure." if example else
                             "La variabile misurata e la provenienza dei dati vanno precisate.",
                "check": "Registrare le condizioni di confronto e il trattamento dei dati mancanti."}
    if phase == "council":
        choices = task["schema"]["properties"]["proposal_id"]["enum"]
        return {"decision": "advance", "proposal_id": next(item for item in choices if item),
                "rationale": "La proposta consente di formulare un protocollo e di esplicitare le incognite.",
                "confidence": 75 if agent["id"] == "dir_sc" else 65,
                "success_criterion": "Il protocollo definisce osservabile, confronto e criterio di fallimento."}
    if phase in ("design", "revise_plan"):
        revised = phase == "revise_plan"
        if example:
            return {"question": objective,
                    "hypothesis": "La griglia riduce lo scarto assoluto medio fra due giudizi su scala 0–100.",
                    "alternative": "L’addestramento dei revisori spiega la riduzione dello scarto.",
                    "method": ("Due coppie giudicano gli stessi elaborati anonimizzati. L’assegnazione della "
                               "griglia alle coppie cambia fra blocchi di elaborati distinti."
                               if revised else "Due coppie valutano elaborati con e senza griglia."),
                    "evidence": "Disponibile soltanto il disegno di studio. Occorre raccogliere giudizi indipendenti.",
                    "success_criterion": "Preregistrare una riduzione di almeno 5 punti dello scarto medio tra condizioni.",
                    "software_need": "Un foglio di raccolta con identificativi, condizione e punteggi basta per il pilota.",
                    "next_step": ("Definire la numerosità su dati pilota, fissare l’ordine dei blocchi e archiviare la griglia."
                                  if revised else "Preparare gli elaborati e una griglia con esempi.")}
        return {"question": objective, "hypothesis": "Da formulare con competenza disciplinare specifica.",
                "alternative": "Considerare una spiegazione concorrente plausibile.",
                "method": "Definire unità di analisi, condizione di confronto e criteri di esclusione.",
                "evidence": "Nel rapporto simulato non sono presenti osservazioni sul tema.",
                "success_criterion": "Scegliere una misura verificabile prima di iniziare la raccolta.",
                "software_need": "La necessità di software resta da dimostrare.",
                "next_step": "Specificare campione e soglia di decisione." if revised else "Specificare il campione."}
    if phase == "audit":
        return {"confound": "Ordine di esposizione e apprendimento." if example else "Possibile effetto di selezione.",
                "correction": "Controbilanciare l’ordine delle condizioni." if example else
                              "Documentare come vengono assegnate le unità alle condizioni.",
                "missing_evidence": "Mancano osservazioni indipendenti e una stima della variabilità."}
    if phase == "protocol":
        return {"observable": "Scarto assoluto fra giudizi su scala 0–100." if example else "Da scegliere per questo tema.",
                "procedure": "Predefinire il confronto, archiviare i dati grezzi e ricalcolare l’esito in modo indipendente.",
                "acceptance": "Riduzione media di almeno 5 punti." if example else "Soglia da preregistrare.",
                "failure": "Riduzione inferiore alla soglia o dati insufficienti per stimarla."}
    if phase == "project_board":
        return {"decision": "ready" if example else "revise",
                "rationale": ("Il piano può passare a uno studio pilota." if example else
                              "Lo schema simulato richiede ancora ipotesi e misure specifiche del tema."),
                "condition": "Riesaminare il protocollo se i dati richiesti non sono disponibili."}
    raise ValueError(f"Fase del progetto sconosciuta: {phase}")
