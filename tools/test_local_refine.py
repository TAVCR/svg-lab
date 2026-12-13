from pathlib import Path
import shutil
import xml.etree.ElementTree as ET

import numpy as np
import pytest
from PIL import Image, ImageDraw

from pipeline.local_refine import refine, render


@pytest.mark.parametrize(
    "matte,ink,x",
    [("white", "#215ea2", 50), ("black", "#ffc200", 123), (None, "#109f42", 80)],
)
def test_offset_detail(tmp_path, matte, ink, x):
    home = Path(shutil.which("potrace") or "tools/potrace/potrace").parent
    if not (home / "potrace").exists():
        pytest.skip("Requires Potrace")
    source = tmp_path / "ref.png"
    svg = tmp_path / "test.svg"
    image = Image.new("RGBA", (240, 240), matte or (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 219, 219), fill="#713380")
    draw.rectangle((x, 100, x + 15, 111), fill=ink)
    image.save(source)
    svg.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="10 10 240 240"><path fill="#713380" d="M30 30h200v200H30Z"/><path fill="{ink}" d="M{x + 12} 110h16v12h-16Z"/></svg>'
    )
    raw, changes = refine(source, svg, home)
    assert len(changes) == 1
    assert changes[0]["reduction"] >= 12
    a, b, c, d = changes[0]["box"]
    assert a <= x < c and b <= 100 < d
    diff = np.any(
        np.asarray(render(ET.fromstring(raw), image.size))
        != np.asarray(render(ET.parse(svg).getroot(), image.size)),
        axis=2,
    )
    assert diff.any()
    diff[b:d, a:c] = False
    assert not diff.any()
    draw.rectangle((x + 6, 104, x + 9, 107), fill="#713380")
    image.save(source)
    assert refine(source, svg, home) == (None, [])
