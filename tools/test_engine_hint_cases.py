"""Comprueba que el sugeridor distingue tinta plana (Potrace) de contenido complejo (Baidu)."""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw  # noqa: E402
from app import _flat_ink_hint  # noqa: E402

with tempfile.TemporaryDirectory() as folder:
    folder = Path(folder)
    # Tinta plana: dos colores sólidos sobre fondo blanco.
    flat = Image.new("RGB", (200, 80), "white")
    draw = ImageDraw.Draw(flat)
    draw.rectangle((10, 10, 90, 70), fill="#19397e")
    draw.ellipse((110, 10, 190, 70), fill="#bd1721")
    flat_path = folder / "flat.png"
    flat.save(flat_path)
    assert _flat_ink_hint(flat_path) == "potrace", _flat_ink_hint(flat_path)
    print("flat.png -> potrace OK")

    # Contenido complejo: degradado continuo.
    gradient = Image.new("RGB", (200, 80))
    for x in range(200):
        for y in range(80):
            gradient.putpixel((x, y), (x + y, (x * 3) % 256, (y * 5) % 256))
    gradient_path = folder / "gradient.png"
    gradient.save(gradient_path)
    assert _flat_ink_hint(gradient_path) == "baidu", _flat_ink_hint(gradient_path)
    print("gradient.png -> baidu OK")

    # Tinta plana con muchos colores (>4 tintas sólidas) -> baidu por paleta amplia.
    rich = Image.new("RGB", (240, 80), "white")
    draw = ImageDraw.Draw(rich)
    for index, color in enumerate(["#19397e", "#bd1721", "#2e7d32", "#f9a825", "#6a1b9a", "#00838f"]):
        draw.rectangle((10 + index * 38, 10, 40 + index * 38, 70), fill=color)
    rich_path = folder / "rich.png"
    rich.save(rich_path)
    assert _flat_ink_hint(rich_path) == "baidu", _flat_ink_hint(rich_path)
    print("rich.png (6 tintas) -> baidu OK")

print("Sugeridor de motor por segmento: OK")