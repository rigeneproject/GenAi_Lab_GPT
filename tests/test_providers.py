import base64
import io
import json
import os
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from lab.providers import ModelClient, ProviderError


SCHEMA = {
    "type": "object", "required": ["finding"], "additionalProperties": False,
    "properties": {"finding": {"type": "string", "minLength": 1}},
}
TASK = {"phase": "debug", "objective": "Verificare il metodo", "instructions": "Esamina.",
        "context": {"reports": []}, "schema": SCHEMA}
IMAGE = {
    "name": "pixel.png", "mime": "image/png",
    "data": base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO8IhKAAAAAASUVORK5CYII="
    ),
}


def client_and_agent(kind="openai", **overrides):
    settings = {"kind": kind, "model": "model-fixture", "vision": True,
                "base_url": "https://api.example.test/v1", "api_key_env": "LAB_KEY_TEST",
                "timeout": 15, **overrides}
    return ModelClient({"providers": {"fixture": settings}}, demo=False), {
        "provider": "fixture", "id": "tester", "role": "verifica", "vision": True,
    }


def reply(kind, content):
    if kind == "gemini":
        body = {"candidates": [{"content": {"parts": [
            {"thought": True, "text": "pensiero interno"}, {"text": content},
        ]}}]}
    elif kind == "anthropic":
        body = {"content": [{"type": "thinking", "thinking": "analisi interna"}, {"type": "text", "text": content}]}
    else:
        body = {"choices": [{"message": {"content": content}}]}
    return io.BytesIO(json.dumps(body).encode())


@patch.dict(os.environ, {"LAB_KEY_TEST": "secret-for-test"})
class ProviderTests(unittest.TestCase):
    def test_adapters_send_real_image_and_parse_report(self):
        endpoints = {
            "openai": "/chat/completions", "openai-compatible": "/chat/completions",
            "gemini": "/models/new-model:generateContent", "anthropic": "/messages",
        }
        for kind, path in endpoints.items():
            with self.subTest(kind=kind):
                client, agent = client_and_agent(kind)
                agent["model"] = "new-model"
                with patch.object(client._http, "open", return_value=reply(kind, '{"finding":"ok"}')) as post:
                    self.assertEqual(client.generate(agent, TASK, [IMAGE]), {"finding": "ok"})
                request = post.call_args.args[0]
                self.assertEqual(post.call_args.kwargs["timeout"], 15)
                self.assertEqual(request.full_url, "https://api.example.test/v1" + path)
                body = json.loads(request.data)
                headers = dict((k.lower(), v) for k, v in request.header_items())
                if kind == "gemini":
                    parts = body["contents"][0]["parts"]
                    prompt = parts[0]["text"]
                    image = parts[1]["inlineData"]
                    self.assertEqual(image["mimeType"], "image/png")
                    encoded = image["data"]
                    self.assertEqual(headers["x-goog-api-key"], "secret-for-test")
                elif kind == "anthropic":
                    self.assertEqual(body["model"], "new-model")
                    parts = body["messages"][0]["content"]
                    prompt = parts[0]["text"]
                    image = parts[1]["source"]
                    self.assertEqual((image["media_type"], image["type"]), ("image/png", "base64"))
                    encoded = image["data"]
                    self.assertEqual(headers["x-api-key"], "secret-for-test")
                    self.assertIn("anthropic-version", headers)
                else:
                    self.assertEqual(body["model"], "new-model")
                    parts = body["messages"][1]["content"]
                    prompt = parts[0]["text"]
                    encoded = parts[1]["image_url"]["url"].removeprefix("data:image/png;base64,")
                    self.assertEqual(headers["authorization"], "Bearer secret-for-test")
                self.assertEqual(base64.b64decode(encoded), IMAGE["data"])
                self.assertEqual(json.loads(prompt)["incarico"], TASK)
                self.assertEqual(json.loads(prompt)["immagini_in_ordine"], ["pixel.png"])
                self.assertNotIn("secret-for-test", request.data.decode())

    def test_local_compatible_without_credentials_and_without_image(self):
        client, agent = client_and_agent("openai-compatible", api_key_env=None, base_url="http://127.0.0.1:1234/v1")
        with patch.object(client._http, "open", return_value=reply("openai", '{"finding":"bene"}')) as post:
            client.generate(agent, TASK, [])
        request = post.call_args.args[0]
        self.assertIsNone(request.get_header("Authorization"))
        body = json.loads(request.data)
        self.assertIsInstance(body["messages"][1]["content"], str)
        self.assertEqual(body["model"], "model-fixture")

    def test_network_failures_hide_service_body_and_key(self):
        for error in [HTTPError("https://example.test", 429, "secret-for-test", {}, io.BytesIO()),
                      URLError("secret-for-test"), TimeoutError("secret-for-test")]:
            with self.subTest(error=type(error).__name__):
                client, agent = client_and_agent()
                with patch.object(client._http, "open", side_effect=error):
                    with self.assertRaises(ProviderError) as raised:
                        client.generate(agent, TASK, [])
                self.assertNotIn("secret-for-test", str(raised.exception))

    def test_require_key_and_both_vision_flags_before_request(self):
        for settings, agent_settings, images in [
            ({"api_key_env": "NONEXISTENT_TEST_KEY"}, {}, []),
            ({"vision": False}, {}, [IMAGE]),
            ({}, {"vision": False}, [IMAGE]),
            ({"base_url": "http://public.example/v1"}, {}, []),
        ]:
            with self.subTest(settings=settings, agent=agent_settings):
                client, agent = client_and_agent(**settings)
                agent.update(agent_settings)
                with patch.object(client._http, "open") as post:
                    with self.assertRaises(ProviderError):
                        client.generate(agent, TASK, images)
                    post.assert_not_called()

    def test_rejects_missing_invalid_and_incomplete_reports(self):
        for content in [None, "", '{"unrelated":42}', '{"finding":1}', '{"finding":" "}', '[]']:
            with self.subTest(content=content):
                client, agent = client_and_agent()
                with patch.object(client._http, "open", return_value=reply("openai", content)):
                    with self.assertRaises(ProviderError):
                        client.generate(agent, TASK, [])

    def test_demo_preserves_target_and_measured_gate_without_network(self):
        client = ModelClient({}, demo=True)
        with patch.object(client._http, "open") as post:
            for eligible, decision in ((False, "retain"), (True, "adopt")):
                result = client.generate({}, {**TASK, "phase": "evaluate", "schema": {},
                                               "context": {"eligible": eligible}}, [])
                self.assertEqual(result["decision"], decision)
            task = {**TASK, "phase": "review", "schema": {}, "context": {
                "target": "studio", "reports": [{"id": "studio", "content": {"claim": "IPOTESI"}}],
            }}
            result = client.generate({}, task, [])
            self.assertEqual(result["target"], "studio")
            self.assertIn("IPOTESI", result["assessment"])
            task = {**TASK, "phase": "proposal", "schema": {}}
            self.assertIn("simulazione", client.generate({}, task, [IMAGE])["limitation"])
            post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
