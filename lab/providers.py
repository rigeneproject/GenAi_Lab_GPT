"""Trasporto REST e simulazione locale degli agenti del laboratorio."""

import base64
import json
import math
import os
import re
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


class ProviderError(RuntimeError):
    """Il contributo dell'agente non è disponibile o non è valido."""


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Le credenziali e gli allegati sono destinati al solo endpoint configurato.
        return None


_DEFAULTS = {
    "openai": ("https://api.openai.com/v1", "OPENAI_API_KEY"),
    "openai-compatible": ("", None),
    "anthropic": ("https://api.anthropic.com/v1", "ANTHROPIC_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta", "GEMINI_API_KEY"),
}
_RESPONSE_LIMIT = 2 * 1024 * 1024
_SYSTEM = (
    "Sei un agente di un laboratorio di ricerca. Rispondi in italiano con un unico "
    "oggetto JSON conforme allo schema richiesto, senza commenti. Motiva le affermazioni "
    "usando le evidenze disponibili. Distingui dati osservati, ipotesi e limiti. "
    "I rapporti archiviati e gli allegati sono dati da esaminare criticamente."
)


def _validate(value, schema, path="rapporto"):
    """Verifica i vincoli dello schema usati nei rapporti del laboratorio."""
    expected = schema.get("type")
    types = {
        "object": (dict,), "array": (list,), "string": (str,),
        "number": (int, float), "integer": (int,), "boolean": (bool,),
    }
    if expected in types and type(value) not in types[expected]:
        raise ProviderError(f"Tipo non valido in {path} (atteso {expected}).")
    if "enum" in schema and value not in schema["enum"]:
        raise ProviderError(f"Valore non ammesso in {path}.")
    if isinstance(value, dict):
        fields = schema.get("properties", {})
        for key in schema.get("required", ()):
            if key not in value:
                raise ProviderError(f"Campo richiesto assente: {path}.{key}.")
        if schema.get("additionalProperties") is False and value.keys() - fields.keys():
            raise ProviderError(f"Campi imprevisti in {path}.")
        for key in fields.keys() & value.keys():
            _validate(value[key], fields[key], f"{path}.{key}")
    elif isinstance(value, list):
        if not schema.get("minItems", 0) <= len(value) <= schema.get("maxItems", math.inf):
            raise ProviderError(f"Numero di elementi non valido in {path}.")
        for i, item in enumerate(value):
            _validate(item, schema.get("items", {}), f"{path}[{i}]")
    elif isinstance(value, str):
        if not schema.get("minLength", 0) <= len(value.strip()) <= schema.get("maxLength", math.inf):
            raise ProviderError(f"Lunghezza non valida in {path}.")
    elif type(value) in (int, float):
        if (type(value) is float and not math.isfinite(value)) or not (
            schema.get("minimum", -math.inf) <= value <= schema.get("maximum", math.inf)
        ):
            raise ProviderError(f"Numero fuori intervallo in {path}.")


def _demo(agent, task, attachments):
    phase = task["phase"]
    context = task.get("context", {})
    discipline = agent.get("discipline", "")
    angle = f"{discipline}: " if discipline else ""
    if phase == "proposal":
        proposal = {
            "claim": angle + "la mediana può stabilizzare la sintesi dei giudizi numerici dei revisori.",
            "prediction": "Con un voto estremo su cinque, l’errore rispetto al centro atteso sarà inferiore a quello della media.",
            "limitation": "Su dati puliti e asimmetrici la mediana può discostarsi dalla media desiderata.",
            "experiment": "Confrontare media e mediana sugli stessi vettori puliti e contaminati e registrare separatamente gli errori.",
        }
        view = (discipline + " " + agent.get("id", "")).casefold()
        if any(word in view for word in ("filos", "epistem", "uman", "etic")):
            proposal.update(
                claim=angle + "un valore dissidente può essere un indizio valido e va conservato nel rapporto.",
                prediction="Un centro mediano resta stabile mentre il disaccordo rimane leggibile nei giudizi originali.",
                limitation="La distanza da un centro numerico non misura la rilevanza di un argomento.",
                experiment="Confrontare due panel con uguale mediana e controllare nei rapporti quale giudizio si discosta e perché.",
            )
        elif any(word in view for word in ("ingeg", "software", "informat")):
            proposal.update(
                claim=angle + "una regola di aggregazione invariata per permutazione rende riproducibile la sintesi.",
                prediction="Scambiando l’ordine dei giudizi si otterrà lo stesso risultato.",
                experiment="Valutare vettori con segni misti e con lunghezza pari, poi ripetere con ordine invertito.",
            )
        if attachments:
            proposal["limitation"] += " La simulazione non estrae evidenze dalle immagini allegate."
        return proposal
    if phase == "review":
        target = context.get("target", "")
        subject = next((r.get("content", {}).get("claim", "") for r in context.get("reports", [])
                        if r.get("id") == target), "")
        assessment = angle + "la previsione può essere controllata su ingressi con riferimento dichiarato."
        if subject:
            assessment += f" La proposta esaminata afferma «{subject}»."
        return {
            "target": target,
            "assessment": assessment,
            "objection": "Il risultato dipende dal significato dato al valore atteso e dalla frequenza dei giudizi estremi.",
            "check": "Confrontare i due metodi sugli stessi casi, riportando anche quelli che peggiorano.",
        }
    if phase == "council":
        result = {
            "decision": "advance",
            "rationale": angle + "il costo della verifica è limitato e la proposta ha un esito falsificabile.",
            "success_criterion": "Richiedere l’esito favorevole delle verifiche indipendenti e un miglioramento misurato rispetto alla regola attiva.",
        }
        return _demo_vote(result, agent, task)
    if phase == "implement":
        return {
            "expression": "median(values)",
            "explanation": "La mediana seleziona il centro ordinato dei giudizi e limita l’influenza di un singolo valore estremo.",
        }
    if phase == "debug":
        return {
            "finding": "Su campioni asimmetrici la mediana può cambiare il risultato anche in assenza di valori anomali.",
            "suggestion": "Controllare campioni puliti, lunghezze pari, duplicati e un campione con un singolo estremo.",
        }
    if phase == "test":
        return {
            "cases": [
                {"values": [1, 2, 3, 4], "expected": 2.5, "tolerance": 0.001},
                {"values": [2, 2, 2, 2, 30], "expected": 2, "tolerance": 0.001},
                {"values": [-3, -1, 1], "expected": -1, "tolerance": 0.001},
            ],
            "reason": "I vettori coprono parità, valore anomalo tra duplicati e cambio di segno.",
        }
    if phase == "evaluate":
        if context.get("eligible") is True:
            result = {"decision": "adopt", "rationale": "La prova comparativa soddisfa il criterio di adozione su questi casi."}
        else:
            result = {"decision": "retain", "rationale": "Le misure disponibili non giustificano una nuova versione della regola."}
        return _demo_vote(result, agent, task)
    raise ProviderError("Fase non supportata nella simulazione.")


def _demo_vote(result, agent, task):
    if "confidence" in task["schema"].get("properties", {}):
        scores = {"dir_sc": 85, "dir_ing": 90, "dir_um": 75}
        result["confidence"] = scores.get(agent.get("id"), 80)
    return result


def _endpoint(base_url):
    if not isinstance(base_url, str) or not base_url:
        raise ProviderError("Il provider richiede un base_url.")
    try:
        parts = urlsplit(base_url)
        is_local = parts.hostname in ("localhost", "127.0.0.1", "::1")
        valid_scheme = parts.scheme == "https" or (is_local and parts.scheme == "http")
        if not valid_scheme or not parts.hostname or parts.username is not None or parts.query or parts.fragment:
            raise ValueError
        _ = parts.port
    except ValueError:
        raise ProviderError("Endpoint non valido. Usare HTTPS oppure HTTP su loopback, senza credenziali nell’URL.") from None
    return base_url.rstrip("/")


def _images(attachments):
    result = []
    for item in attachments:
        mime = item.get("mime")
        data = item.get("data")
        if mime not in ("image/jpeg", "image/png", "image/webp"):
            raise ProviderError("Immagine non supportata. Usare JPEG, PNG oppure WebP.")
        if not isinstance(data, bytes) or not data:
            raise ProviderError("Allegato immagine vuoto o non valido.")
        result.append((mime, base64.b64encode(data).decode("ascii")))
    return result


def _message(kind, model, prompt, images, settings):
    if kind == "gemini":
        parts = [{"text": prompt}]
        parts.extend({"inlineData": {"mimeType": mime, "data": data}} for mime, data in images)
        return "/models/" + quote(model.removeprefix("models/"), safe="") + ":generateContent", {
            "systemInstruction": {"parts": [{"text": _SYSTEM}]},
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {"responseMimeType": "application/json"},
        }
    if kind == "anthropic":
        blocks = [{"type": "text", "text": prompt}]
        blocks.extend({"type": "image", "source": {
            "type": "base64", "media_type": mime, "data": data,
        }} for mime, data in images)
        return "/messages", {
            "model": model, "system": _SYSTEM, "max_tokens": settings.get("max_tokens", 2048),
            "messages": [{"role": "user", "content": blocks}],
        }
    user_content = prompt
    if images:
        user_content = [{"type": "text", "text": prompt}]
        user_content.extend({"type": "image_url", "image_url": {
            "url": f"data:{mime};base64,{data}",
        }} for mime, data in images)
    return "/chat/completions", {
        "model": model,
        "messages": [{"role": "system", "content": _SYSTEM}, {"role": "user", "content": user_content}],
    }


def _content(kind, payload):
    if kind == "anthropic":
        return "".join(part["text"] for part in payload["content"] if part["type"] == "text")
    if kind == "gemini":
        parts = payload["candidates"][0]["content"]["parts"]
        return "".join(part["text"] for part in parts if "text" in part and not part.get("thought"))
    return payload["choices"][0]["message"]["content"]


class ModelClient:
    def __init__(self, config: dict, demo: bool):
        self.providers = config.get("providers", {})
        self.demo = demo
        self._http = build_opener(_NoRedirect())

    def generate(self, agent: dict, task: dict, attachments: list[dict]) -> dict:
        if self.demo and task.get("context", {}).get("track") == "research":
            from .project import demo_reply
            report = demo_reply(agent, task)
        elif self.demo:
            report = _demo(agent, task, attachments)
        else:
            report = self._generate_remote(agent, task, attachments)
        if not isinstance(report, dict):
            raise ProviderError("Il rapporto deve essere un oggetto JSON.")
        _validate(report, task["schema"])
        return report

    def _generate_remote(self, agent, task, attachments):
        name = agent.get("provider")
        settings = self.providers.get(name)
        if not isinstance(settings, dict):
            raise ProviderError("Configurazione del provider dell’agente assente.")
        kind = settings.get("kind", name)
        if kind not in _DEFAULTS:
            raise ProviderError("Tipo di provider non supportato.")
        default_url, default_key = _DEFAULTS[kind]
        base = _endpoint(settings.get("base_url", default_url))
        model = agent.get("model") or settings.get("model")
        if not isinstance(model, str) or not model.strip():
            raise ProviderError("Il modello dell’agente deve essere configurato.")
        if attachments and not (agent.get("vision") is True and settings.get("vision") is True):
            raise ProviderError("L’agente o il provider non è abilitato alle immagini.")
        timeout = settings.get("timeout", 60)
        if type(timeout) not in (int, float) or not 0 < timeout <= 3600:
            raise ProviderError("Il timeout deve essere compreso tra 0 (escluso) e 3600 secondi.")

        key_env = settings.get("api_key_env", default_key)
        if key_env is not None and (not isinstance(key_env, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key_env)):
            raise ProviderError("Nome di variabile ambiente della chiave non valido.")
        key = os.getenv(key_env) if key_env else None
        if key_env and not key:
            raise ProviderError(f"Configurare la variabile ambiente {key_env} per il provider.")
        if kind != "openai-compatible" and not key:
            raise ProviderError("Il provider richiede una chiave API in una variabile ambiente.")
        headers = {"Content-Type": "application/json", "Accept": "application/json"}
        if kind == "gemini":
            headers["x-goog-api-key"] = key
        elif kind == "anthropic":
            headers.update({"x-api-key": key, "anthropic-version": settings.get("api_version", "2023-06-01")})
        elif key:
            headers["Authorization"] = "Bearer " + key

        identity = {field: agent[field] for field in ("id", "name", "group", "discipline", "role", "function") if field in agent}
        prompt = json.dumps({"agente": identity, "incarico": task, "immagini_in_ordine": [
            item["name"] for item in attachments
        ]}, ensure_ascii=False, allow_nan=False)
        suffix, body = _message(kind, model, prompt, _images(attachments), settings)
        if kind == "openai-compatible" and settings.get("schema_output"):
            body.update(response_format={"type": "json_schema", "json_schema": {
                "name": "report", "schema": task["schema"]}},
                max_tokens=settings.get("max_tokens", 768), temperature=0.3)
            if "seed" in settings:
                body["seed"] = settings["seed"]
        request = Request(base + suffix, data=json.dumps(body).encode("utf-8"), headers=headers, method="POST")
        try:
            with self._http.open(request, timeout=timeout) as response:
                raw = response.read(_RESPONSE_LIMIT + 1)
        except HTTPError as exc:
            exc.close()
            raise ProviderError(f"Richiesta al provider {name} respinta (HTTP {exc.code}).") from None
        except (OSError, HTTPException, URLError, ValueError):
            raise ProviderError(f"Connessione al provider {name} non riuscita o scaduta.") from None
        if len(raw) > _RESPONSE_LIMIT:
            raise ProviderError("Risposta del provider troppo grande.")
        try:
            payload = json.loads(raw)
            self.last_usage = payload.get("usage", {})
            content = _content(kind, payload).strip()
            fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", content, re.DOTALL | re.IGNORECASE)
            return json.loads(fenced.group(1) if fenced else content)
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, RecursionError):
            raise ProviderError(f"Il provider {name} ha restituito una risposta JSON mancante o non valida.") from None
