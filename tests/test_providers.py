"""Providers against a scripted local HTTP server (no real network, no keys)."""

import json
import os
import tempfile
import unittest
from pathlib import Path

from providers import (
    CloudNotAllowed,
    ConfigError,
    NoJudgeAvailable,
    ProviderError,
    audit,
    cloud_provider,
    load_config,
    make_provider,
    resolve_judge,
)
from providers.config import is_local_host
from tests.helpers import FakeServer, sample_image

OK_CHAT = {"choices": [{"message": {"content": '{"ok": true}'}}]}


def config_with(server_url: str, extra: str = "", tmp: Path | None = None):
    text = f"""
[local]
url = "{server_url}/v1"
model = "qwen-test"
[local.extra_body]
chat_template_kwargs = {{ enable_thinking = false }}

[cloud.anthropic]
kind = "anthropic"
url = "{server_url}"
model = "claude-test"
api_key_env = "TEST_ANTHROPIC_KEY"

[cloud.gemini]
kind = "gemini"
url = "{server_url}"
model = "gemini-test"
api_key_env = "TEST_GEMINI_KEY"

[cloud.openai]
kind = "openai-compat"
url = "{server_url}/v1"
model = "gpt-test"
api_key_env = "TEST_OPENAI_KEY"
token_param = "max_completion_tokens"

[judge]
cloud = "anthropic"
{extra}
"""
    path = Path(tmp or tempfile.mkdtemp()) / "svg_lab.toml"
    path.write_text(text, encoding="utf-8")
    return load_config(path, env={})


class LocalProvider(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.image = sample_image(self.tmp)

    def test_request_shape_and_audit(self):
        with FakeServer() as server:
            server.replies["/v1/chat/completions"] = [(200, OK_CHAT)]
            cfg = config_with(server.url, tmp=self.tmp)
            provider = make_provider(cfg.local)
            reply = provider.ask(
                [self.image],
                "describe",
                max_tokens=123,
                audit_dir=self.tmp,
                default_seed=42,
            )
        self.assertEqual(reply, '{"ok": true}')
        sent = server.requests[0]["json"]
        self.assertEqual(sent["model"], "qwen-test")
        self.assertEqual(sent["max_tokens"], 123)
        self.assertEqual(sent["seed"], 42)
        self.assertEqual(sent["chat_template_kwargs"], {"enable_thinking": False})
        parts = sent["messages"][0]["content"]
        self.assertTrue(
            parts[0]["image_url"]["url"].startswith("data:image/png;base64,")
        )
        self.assertEqual(parts[1], {"type": "text", "text": "describe"})
        self.assertNotIn("authorization", server.requests[0]["headers"])
        entry = json.loads((self.tmp / audit.LOG_NAME).read_text().splitlines()[0])
        self.assertEqual(
            (
                entry.get("prompt"),
                entry["cloud"],
                entry["bytes_sent"],
                entry["params"]["seed"],
            ),
            (None, False, 0, 42),
        )

    def test_random_seed_is_recorded_when_none_configured(self):
        with FakeServer() as server:
            server.replies["/v1/chat/completions"] = [(200, OK_CHAT)]
            provider = make_provider(config_with(server.url, tmp=self.tmp).local)
            provider.ask([self.image], "x", audit_dir=self.tmp)
        entry = json.loads((self.tmp / audit.LOG_NAME).read_text().splitlines()[0])
        self.assertIsInstance(entry["params"]["seed"], int)
        self.assertEqual(server.requests[0]["json"]["seed"], entry["params"]["seed"])

    def test_ready_uses_models_endpoint(self):
        with FakeServer() as server:
            server.replies["/v1/models"] = [(200, {"data": []})]
            self.assertTrue(
                make_provider(config_with(server.url, tmp=self.tmp).local).ready()
            )
        with FakeServer() as server:
            server.replies["/v1/models"] = [(503, {})]
            self.assertFalse(
                make_provider(config_with(server.url, tmp=self.tmp).local).ready()
            )

    def test_local_http_error_is_not_retried(self):
        with FakeServer() as server:
            server.replies["/v1/chat/completions"] = [(500, {"error": "boom"})]
            provider = make_provider(config_with(server.url, tmp=self.tmp).local)
            with self.assertRaises(ProviderError):
                provider.ask([self.image], "x")
        self.assertEqual(len(server.requests), 1)


class CloudProviders(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.image = sample_image(self.tmp)
        os.environ.update(
            TEST_ANTHROPIC_KEY="sk-ant-secret-123456",
            TEST_GEMINI_KEY="g-secret-123456",
            TEST_OPENAI_KEY="sk-openai-secret-123456",
        )
        self.addCleanup(
            lambda: [
                os.environ.pop(k, None)
                for k in ("TEST_ANTHROPIC_KEY", "TEST_GEMINI_KEY", "TEST_OPENAI_KEY")
            ]
        )

    def ask(self, name, replies, path, **kw):
        with FakeServer() as server:
            server.replies[path] = replies
            cfg = config_with(server.url, tmp=self.tmp)
            provider = cloud_provider(cfg, name, consent=True)
            provider.backoff = (0.0, 0.0)
            try:
                text = provider.ask(
                    [self.image],
                    "judge this",
                    system="be strict",
                    audit_dir=self.tmp,
                    **kw,
                )
            finally:
                pass
        return server, text

    def test_anthropic(self):
        server, text = self.ask(
            "anthropic",
            [
                (
                    200,
                    {
                        "content": [
                            {"type": "text", "text": "A"},
                            {"type": "text", "text": "B"},
                        ]
                    },
                )
            ],
            "/v1/messages",
            max_tokens=50,
        )
        request = server.requests[0]
        self.assertEqual(text, "AB")
        self.assertEqual(request["headers"]["x-api-key"], "sk-ant-secret-123456")
        self.assertEqual(request["headers"]["anthropic-version"], "2023-06-01")
        body = request["json"]
        self.assertEqual(
            (body["model"], body["max_tokens"], body["system"]),
            ("claude-test", 50, "be strict"),
        )
        self.assertEqual(
            body["messages"][0]["content"][0]["source"]["media_type"], "image/png"
        )
        self.assertNotIn("seed", body)

    def test_gemini(self):
        server, text = self.ask(
            "gemini",
            [(200, {"candidates": [{"content": {"parts": [{"text": "hola"}]}}]})],
            "/v1beta/models/gemini-test:generateContent",
            max_tokens=77,
        )
        request = server.requests[0]
        self.assertEqual(text, "hola")
        self.assertEqual(request["headers"]["x-goog-api-key"], "g-secret-123456")
        self.assertNotIn(
            "key=", request["path"], "the key must travel in a header, not the URL"
        )
        body = request["json"]
        self.assertEqual(body["generationConfig"]["maxOutputTokens"], 77)
        self.assertIn("inline_data", body["contents"][0]["parts"][0])
        self.assertEqual(body["systemInstruction"]["parts"][0]["text"], "be strict")

    def test_openai_compat_cloud_uses_token_param_and_bearer(self):
        server, text = self.ask(
            "openai", [(200, OK_CHAT)], "/v1/chat/completions", max_tokens=9
        )
        request = server.requests[0]
        self.assertEqual(
            request["headers"]["authorization"], "Bearer sk-openai-secret-123456"
        )
        self.assertEqual(request["json"]["max_completion_tokens"], 9)
        self.assertNotIn("max_tokens", request["json"])

    def test_audit_counts_bytes_sent_to_cloud(self):
        self.ask(
            "anthropic",
            [(200, {"content": [{"type": "text", "text": "x"}]})],
            "/v1/messages",
        )
        summary = audit.summarize(self.tmp)
        self.assertEqual(summary["cloud_calls"], 1)
        self.assertGreater(summary["cloud_bytes"], 0)
        self.assertEqual(summary["local_calls"], 0)
        self.assertEqual(summary["cloud_providers"], ["anthropic:claude-test"])

    def test_retries_on_5xx_then_succeeds(self):
        server, text = self.ask(
            "anthropic",
            [
                (529, {"error": "overloaded"}),
                (200, {"content": [{"type": "text", "text": "fine"}]}),
            ],
            "/v1/messages",
        )
        self.assertEqual(text, "fine")
        self.assertEqual(len(server.requests), 2)

    def test_4xx_not_retried_and_key_scrubbed(self):
        with FakeServer() as server:
            server.replies["/v1/messages"] = [
                (401, {"error": "bad key sk-ant-secret-123456"})
            ]
            provider = cloud_provider(
                config_with(server.url, tmp=self.tmp), "anthropic", consent=True
            )
            provider.backoff = (0.0, 0.0)
            with self.assertRaises(ProviderError) as ctx:
                provider.ask([self.image], "x")
        self.assertEqual(len(server.requests), 1)
        self.assertNotIn("sk-ant-secret", str(ctx.exception))

    def test_missing_key_is_clear_error(self):
        os.environ.pop("TEST_ANTHROPIC_KEY")
        with FakeServer() as server:
            provider = cloud_provider(
                config_with(server.url, tmp=self.tmp), "anthropic", consent=True
            )
            with self.assertRaises(ProviderError) as ctx:
                provider.ask([self.image], "x")
        self.assertIn("TEST_ANTHROPIC_KEY", str(ctx.exception))
        self.assertEqual(server.requests, [])


class Consent(unittest.TestCase):
    def test_cloud_provider_needs_consent(self):
        with FakeServer() as server:
            cfg = config_with(server.url)
            with self.assertRaises(CloudNotAllowed):
                cloud_provider(cfg, "anthropic", consent=False)
            self.assertIsNotNone(cloud_provider(cfg, "anthropic", consent=True))

    def test_master_switch_beats_consent(self):
        with FakeServer() as server:
            cfg = config_with(server.url, extra="")
            off = load_config(Path(cfg.source), env={"SVG_LAB_CLOUD": "off"})
            self.assertFalse(off.cloud_enabled)
            with self.assertRaises(CloudNotAllowed):
                cloud_provider(off, "anthropic", consent=True)


class ConfigRules(unittest.TestCase):
    def write(self, text):
        path = Path(tempfile.mkdtemp()) / "c.toml"
        path.write_text(text)
        return path

    def test_local_must_be_local(self):
        for host, expected in [
            ("127.0.0.1", True),
            ("localhost", True),
            ("172.20.0.1", False),
            ("10.1.2.3", False),
            ("192.168.1.9", False),
            ("::1", True),
            ("api.example.com", False),
            ("8.8.8.8", False),
        ]:
            self.assertEqual(is_local_host(host), expected, host)
        with self.assertRaises(ConfigError):
            load_config(
                self.write(
                    '[local]\nurl = "https://api.example.com/v1"\nmodel = "m"\n'
                ),
                env={},
            )

    def test_keys_never_in_file(self):
        with self.assertRaises(ConfigError):
            load_config(
                self.write(
                    '[cloud.x]\nkind="anthropic"\nmodel="m"\napi_key="sk-123"\n'
                ),
                env={},
            )

    def test_placeholder_model_rejected(self):
        with self.assertRaises(ConfigError):
            load_config(
                self.write(
                    '[cloud.g]\nkind="gemini"\nmodel="REEMPLAZA-CON-EL-ID"\napi_key_env="K"\n'
                ),
                env={},
            )

    def test_cloud_requires_https_unless_local_test_host(self):
        with self.assertRaises(ConfigError):
            load_config(
                self.write(
                    '[cloud.x]\nkind="anthropic"\nurl="http://api.example.com"\nmodel="m"\n'
                ),
                env={},
            )

    def test_env_only_local(self):
        cfg = load_config(
            None,
            env={
                "SVG_LAB_LOCAL_VLM_URL": "http://127.0.0.1:18766/v1",
                "SVG_LAB_LOCAL_VLM_MODEL": "q",
            },
            app_root=Path(tempfile.mkdtemp()),
        )
        self.assertEqual(
            (cfg.local.model, cfg.local.is_cloud, cfg.source), ("q", False, "env")
        )
        self.assertTrue(
            cfg.local.extra_body["chat_template_kwargs"]["enable_thinking"] is False
        )

    def test_unknown_judge_rejected(self):
        with self.assertRaises(ConfigError):
            load_config(self.write('[judge]\ncloud = "nobody"\n'), env={})


class JudgeResolution(unittest.TestCase):
    def setUp(self):
        os.environ["TEST_ANTHROPIC_KEY"] = "k-123456789"
        self.addCleanup(lambda: os.environ.pop("TEST_ANTHROPIC_KEY", None))
        self.server = FakeServer()
        self.server.__enter__()
        self.addCleanup(self.server.__exit__)
        self.cfg = config_with(self.server.url)

    def test_auto_prefers_local_even_with_consent(self):
        choice = resolve_judge(self.cfg, "auto", consent=True, local_ready=True)
        self.assertEqual(choice.kind, "local")
        self.assertFalse(choice.is_cloud)

    def test_auto_falls_back_to_cloud_only_with_consent(self):
        with self.assertRaises(NoJudgeAvailable):
            resolve_judge(self.cfg, "auto", consent=False, local_ready=False)
        choice = resolve_judge(self.cfg, "auto", consent=True, local_ready=False)
        self.assertEqual((choice.kind, choice.provider.name), ("cloud", "anthropic"))

    def test_local_never_uses_cloud(self):
        with self.assertRaises(NoJudgeAvailable):
            resolve_judge(self.cfg, "local", consent=True, local_ready=False)

    def test_cloud_needs_consent_and_enabled(self):
        with self.assertRaises(CloudNotAllowed):
            resolve_judge(self.cfg, "cloud", consent=False, local_ready=True)
        choice = resolve_judge(self.cfg, "cloud", consent=True, local_ready=True)
        self.assertTrue(choice.is_cloud)

    def test_codex_cli_is_last_resort(self):
        os.environ.pop("TEST_ANTHROPIC_KEY")
        choice = resolve_judge(
            self.cfg, "cloud", consent=True, local_ready=True, codex_available=True
        )
        self.assertEqual(choice.kind, "codex-cli")
        with self.assertRaises(NoJudgeAvailable):
            resolve_judge(
                self.cfg, "cloud", consent=True, local_ready=True, codex_available=False
            )


if __name__ == "__main__":
    unittest.main()
