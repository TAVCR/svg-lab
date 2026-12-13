from pathlib import Path
import pytest
from pipeline import svg_guard, vision
import app


def test_static_only(tmp_path):
    path = tmp_path / "sample.svg"
    path.write_text('<svg xmlns="http://www.w3.org/2000/svg"><script/><path onclick="x" fill="url(http://example.org)" d="M0 0L1 1"/><set/></svg>')
    root = svg_guard.parse(path).getroot()
    assert len(root) == 1 and root[0].attrib == {"d":"M0 0L1 1"}


@pytest.mark.parametrize("tag", ["style", "image", "use"])
def test_reject_unsupported(tag, tmp_path):
    path = tmp_path / "sample.svg"
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg"><{tag}/></svg>')
    with pytest.raises(ValueError):
        svg_guard.parse(path)


def test_loopback_only():
    with pytest.raises(ValueError):
        vision.LocalVision("https://example.org/v1")


def test_local_review(tmp_path, monkeypatch):
    source = Path("examples/0.png")
    (tmp_path / "preview.png").write_bytes(source.read_bytes())
    (tmp_path / "result.svg").write_bytes(Path("examples/0-potrace.svg").read_bytes())
    monkeypatch.setitem(app.JOBS, "review", dict(folder=tmp_path, input=source, engine_requested="review-local", review_options=[]))
    monkeypatch.setattr(app, "_ask_codex_cli", lambda *a, **k: pytest.fail("cloud"))
    monkeypatch.setattr(app, "_ask_qwen", lambda *a: '{"accepted":true,"quality":98,"winner":"new"}')
    review = app._review_candidate("review", dict(folder=tmp_path, result=dict(requested_engine="curve-inks")))
    assert review["quality"] == 98
