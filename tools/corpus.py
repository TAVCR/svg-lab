"""Deterministic CPU benchmark without saved user jobs or remote inference."""
import csv
import tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import cairosvg
import app
from pipeline import svg_guard


def generate(index):
    image = Image.new("RGBA", (256, 128))
    pen = ImageDraw.Draw(image)
    ink = ["#165680", "#af2646", "#137558", "#262944", "#992674"][index % 5]
    size = 2 + index % 5
    kind = index // 5
    if kind == 0:
        pen.polygon([(16, 110), (72, 14), (118, 110)], fill=ink)
        pen.ellipse((131, 15, 229, 113), outline=ink, width=size * 3)
    elif kind == 1:
        for x in range(20, 230, 50):
            pen.ellipse((x, 40, x + 30, 70), fill=ink)
            pen.rectangle((x, 79, x + 30, 84), fill="#e89621")
    elif kind == 2:
        pen.text((8, 39), "LAB 01.  Aa", font=ImageFont.truetype("DejaVuSans.ttf", 24 + size), fill=ink)
    elif kind == 3:
        for x in range(12, 111, 16):
            pen.line((x, 105, x + 83, 18), fill=ink, width=size)
    elif kind == 4:
        for x in (10, 95, 180):
            pen.ellipse((x, 28, x + 65, 93), outline=ink, width=size)
            pen.ellipse((x + 22, 50, x + 43, 71), fill=ink)
    else:
        for x in range(16, 240):
            pen.line((x, 28, x, 98), fill=(x, 42 + size, 255-x))
    return image


def main():
    output = Path("outputs/corpus")
    output.mkdir(parents=True, exist_ok=True)
    app.JOBS["cpu"] = dict(logs=[], cancel_requested=False)
    with (output / "scores.csv").open("w", newline="") as stream:
        report = csv.writer(stream)
        report.writerow(["case", "engine", "similarity", "error"])
        for i in range(30):
            source = output / f"{i}.png"
            generate(i).save(source)
            for engine in ("potrace", "vtracer"):
                with tempfile.TemporaryDirectory() as folder:
                    temp = Path(folder)
                    raw = temp / "raw.svg"
                    target = output / f"{i}-{engine}.svg"
                    preview = target.with_suffix(".png")
                    try:
                        if engine == "potrace":
                            app._trace_flat_inks("cpu", source, temp, raw, curves=True)
                        else:
                            app._run_vtracer("cpu", source, raw, fidelity=True)
                        app.sanitize_and_crop(raw, target, True)
                        svg_guard.optimize(target)
                        cairosvg.svg2png(url=str(target), write_to=str(preview))
                        report.writerow([i, engine, app._visual_similarity(source, preview), ""])
                    except Exception as exc:
                        report.writerow([i, engine, "", str(exc)[:160]])
    with (output / "scores.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    for engine in ("potrace", "vtracer"):
        scores = [int(row["similarity"]) for row in rows if row["engine"] == engine and row["similarity"]]
        print(engine, len(scores), sum(scores) / max(1, len(scores)))
        if len(scores) < 25 or sum(scores) < 75 * len(scores):
            raise RuntimeError(f"Check {engine} failures in {output}/scores.csv")


if __name__ == "__main__":
    main()
