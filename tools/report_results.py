"""Agrupa resultados históricos de SVG LAB (completed.json) sin ejecutar inferencia.

Métricas medidas a partir de los trabajos ya completados en data/jobs:
motor usado, similitud visual (0-100), complejidad del SVG (formas/rutas),
problemas de vectorización y número de reintentos por región.
"""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JOBS_DIR = ROOT / "data" / "jobs"


def main() -> None:
    rows = []
    for manifest in JOBS_DIR.glob("*/completed.json"):
        try:
            saved = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        result = saved.get("result") or {}
        rows.append({
            "id": manifest.parent.name,
            "status": saved.get("status"),
            "has_result": bool(result),
            "engine": result.get("engine") or saved.get("engine"),
            "requested": saved.get("requested_engine"),
            "similarity": result.get("similarity"),
            "shapes": result.get("shapes"),
            "paths": result.get("paths"),
            "issues": len(result.get("vector_issues") or []),
            "regions": len(result.get("regions") or []),
            "retry": saved.get("region_retry_number", 0),
            "elapsed": saved.get("elapsed_seconds"),
        })

    done = [row for row in rows if row["status"] == "done" and row["has_result"]]
    errors = [row for row in rows if row["status"] in {"error", "cancelled"}]
    print(f"Trabajos con manifiesto: {len(rows)} · completados: {len(done)} · error/cancelados: {len(errors)}")

    by_engine = Counter(row["engine"] for row in done)
    print("\nMotor final (trabajos completados):")
    for engine, count in by_engine.most_common():
        similarities = [row["similarity"] for row in done if row["engine"] == engine and isinstance(row["similarity"], (int, float))]
        shapes = [row["shapes"] for row in done if row["engine"] == engine and isinstance(row["shapes"], int)]
        if similarities:
            print(f"  {engine}: n={count} · similitud media {statistics.mean(similarities):.1f} · mediana {statistics.median(similarities):.1f}"
                  + (f" · formas medias {statistics.mean(shapes):.0f}" if shapes else ""))
        else:
            print(f"  {engine}: n={count}")

    with_similarity = [row["similarity"] for row in done if isinstance(row["similarity"], (int, float))]
    if with_similarity:
        buckets = Counter(min(9, int(value // 10)) for value in with_similarity)
        print("\nDistribución de similitud (bloques de 10):")
        for bucket in sorted(buckets):
            print(f"  {bucket * 10}-{bucket * 10 + 9}: {buckets[bucket]}")

    issues = sum(row["issues"] for row in done)
    retries = sum(1 for row in done if row["retry"] > 0)
    print(f"\nCon problemas de vectorización: {issues} casos · con reintentos por región: {retries} trabajos")
    elapsed = [row["elapsed"] for row in done if isinstance(row["elapsed"], (int, float)) and row["elapsed"] > 0]
    if elapsed:
        print(f"Tiempo total medido: {sum(elapsed) / 3600:.1f} h · mediana por trabajo {statistics.median(elapsed):.0f} s")


if __name__ == "__main__":
    sys.exit(main())