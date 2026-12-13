from types import SimpleNamespace
from pathlib import Path
import shutil
import pytest
from PIL import Image, ImageDraw
from pipeline import run as runner


def test_failed_font_preserves_curves_and_counter(tmp_path, monkeypatch):
    home = Path(shutil.which("potrace") or "tools/potrace/potrace").parent
    if not (home / "potrace").exists():
        pytest.skip("Requires Potrace")
    app = SimpleNamespace(
        JOBS={"demo": {}}, POTRACE_HOME=home, _scope_svg_ids=lambda *args: None
    )
    crop = Image.new("RGBA", (480, 320))
    draw = ImageDraw.Draw(crop)
    draw.ellipse((10, 10, 470, 310), fill="#256a32")
    draw.ellipse((80, 70, 400, 250), fill=(0, 0, 0, 0))
    original = crop.resize((120, 80), Image.Resampling.LANCZOS)
    mask = original.copy()
    mask.putalpha(original.getchannel("A").point(lambda n: 255 if n > 127 else 0))
    part = dict(kind="texto_fuente", box=(0, 0, 120, 80), crop=mask)
    monkeypatch.setattr(
        runner,
        "fit",
        lambda *args: (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 120 80"><rect width="120" height="80"/></svg>',
            "wrong",
        ),
    )
    root, rows = runner.run(
        app,
        "demo",
        [part],
        original.size,
        tmp_path,
        dict(tries=2, threshold=0.95, texts={"0": "O"}, source_image=original),
        direct=lambda *args: pytest.fail("Unnecessary model call"),
    )
    assert rows[0]["engine"] == "smooth"
    assert "font" not in rows[0]
    assert rows[0]["holes"]
    assert len(root.findall(".//{*}path")) == 1
