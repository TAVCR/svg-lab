import asyncio
import inspect
import io
import time

import pytest
from fastapi import UploadFile, HTTPException
import app
from pipeline import svg_guard
from tests.helpers import FakeServer, sample_image


def submit(source, **fields):
    defaults = {
        k: v.default.default
        for k, v in inspect.signature(app.create_job).parameters.items()
    }
    defaults.update(fields)
    defaults["file"] = UploadFile(
        io.BytesIO(source.read_bytes()), filename="sample.png"
    )
    task = asyncio.run(app.create_job(**defaults))
    for _ in range(200):
        job = app.JOBS[task["id"]]
        if app.ACTIVE_JOB_ID is None:
            assert job["status"] == "done", job["error"]
            return job
        time.sleep(0.025)
    pytest.fail("timeout")


def test_generating_and_judging(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "JOBS_DIR", tmp_path)
    monkeypatch.setattr(app, "JOBS", {})
    monkeypatch.setattr(app, "gpu_status", lambda: dict(name=None, free_mb=None))
    monkeypatch.setenv("TEST_SECRET", "test-key-do-not-log")
    monkeypatch.delenv("SVG_LAB_CLOUD", raising=False)
    config = tmp_path / "settings.toml"
    monkeypatch.setenv("SVG_LAB_CONFIG", str(config))
    source = sample_image(tmp_path)
    with FakeServer() as server:
        config.write_text(f'''[judge]
prefer="local"
[local]
url="{server.url}/v1"
model="on-device"
[cloud.demo]
url="{server.url}/v1"
model="test-vision"
api_key_env="TEST_SECRET"
''')
        for engine in ("cloud-llm", "review-cloud"):
            with pytest.raises(HTTPException) as err:
                submit(source, engine=engine, provider_name="demo")
            assert err.value.status_code == 403
        assert not server.requests
        drawing = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 32"><path fill="#143cc8" d="M8 8H40V24H8Z"/></svg>'
        verdict = '{"quality":97,"accepted":true,"winner":"new"}'
        server.replies["/v1/chat/completions"] = [
            (200, {"choices": [{"message": {"content": s}}]})
            for s in [drawing, verdict, verdict]
        ]
        job = submit(
            source,
            engine="cloud-llm",
            provider_name="demo",
            cloud_consent=True,
            compare=True,
            directed=True,
        )
        assert job["result"]["filename"].startswith("test-vision-")
        for engine in ("review-local", "review-cloud"):
            check = submit(
                source,
                engine=engine,
                provider_name="demo",
                candidate_id=job["id"],
                cloud_consent=engine == "review-cloud",
            )
            assert check["review"]["quality"] == 97
        assert [r["json"]["model"] for r in server.requests] == [
            "test-vision",
            "on-device",
            "test-vision",
        ]
        monkeypatch.setenv("SVG_LAB_CLOUD", "off")
        with pytest.raises(HTTPException) as err:
            submit(source, engine="cloud-llm", provider_name="demo", cloud_consent=True)
        assert err.value.status_code == 403 and len(server.requests) == 3


@pytest.mark.parametrize(
    "markup",
    [
        '<path id="x"/><g id="x"/>',
        '<image href="data:image/png;base64,AA"/>',
        "<style>@import url(http://example.org)</style>",
    ],
)
def test_reject_untrusted(tmp_path, markup):
    p = tmp_path / "in.svg"
    p.write_text(f'<svg xmlns="http://www.w3.org/2000/svg">{markup}</svg>')
    with pytest.raises(ValueError):
        svg_guard.parse(p)


def test_auto_review_offline_uses_only_local(tmp_path, monkeypatch):
    source = sample_image(tmp_path)
    (tmp_path / "preview.png").write_bytes(source.read_bytes())
    (tmp_path / "result.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg"><path d="M1 1L3 3"/></svg>'
    )
    monkeypatch.setitem(
        app.JOBS,
        "offline",
        dict(
            input=source,
            folder=tmp_path,
            engine_requested="review-local",
            review_options=[],
        ),
    )
    monkeypatch.setattr(app, "_ask_codex_cli", lambda *a, **k: pytest.fail("external"))
    monkeypatch.setattr(
        app, "_native_vision", lambda *a: '{"quality":92,"accepted":true}'
    )
    with FakeServer() as server:
        cfg = tmp_path / "local.toml"
        cfg.write_text(
            f'[judge]\nprefer="auto"\n[local]\nmodel="test"\nurl="{server.url}/v1"'
        )
        monkeypatch.setenv("SVG_LAB_CONFIG", str(cfg))
        answer = app._review_candidate(
            "offline", dict(folder=tmp_path, result=dict(requested_engine="curve-inks"))
        )
        assert answer["quality"] == 92
        assert [r["method"] for r in server.requests] == ["GET"]
