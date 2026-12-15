"""Per-job record of every model call (what was asked, of whom, what was sent).

One JSON line per call in ``<job folder>/ai-calls.jsonl``. Images are recorded
by hash and size only (the job folder already holds the originals). Prompt and response logging requires explicit opt-in.
"""

from __future__ import annotations

import hashlib
import os
import json
import threading
import time
from pathlib import Path
from typing import Any

LOG_NAME = "ai-calls.jsonl"
_LOCK = threading.Lock()
_MAX_REPLY = 20000


def record(
    folder: Path,
    *,
    provider: str,
    kind: str,
    model: str,
    is_cloud: bool,
    prompt: str,
    system: str | None,
    images: list[tuple[str, int, str]],
    params: dict[str, Any],
    response: str,
    elapsed: float,
    error: str | None,
) -> None:
    entry = {
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "provider": provider,
        "kind": kind,
        "model": model,
        "cloud": is_cloud,
        "prompt": prompt,
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "system": system,
        "images": [
            {"sha256": sha, "bytes": size, "mime": mime} for sha, size, mime in images
        ],
        "bytes_sent": sum(size for _, size, _ in images) if is_cloud else 0,
        "params": params,
        "response": response[:_MAX_REPLY],
        "response_chars": len(response),
        "elapsed_s": round(elapsed, 3),
        "error": error,
    }
    if os.getenv("SVG_LAB_LOG_PROMPTS") != "1":
        for key in ("prompt", "system", "response"):
            entry.pop(key)
        entry["error"] = error.split(":")[0] if error else None
    try:
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        with _LOCK, open(folder / LOG_NAME, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        # Auditing must never break a job.
        pass


def summarize(folder: Path) -> dict[str, Any]:
    """Counts for the UI: local vs cloud calls and bytes sent to the cloud."""
    summary: dict[str, Any] = {
        "local_calls": 0,
        "cloud_calls": 0,
        "cloud_bytes": 0,
        "cloud_providers": [],
    }
    path = Path(folder) / LOG_NAME
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return summary
    providers: set[str] = set()
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("cloud"):
            summary["cloud_calls"] += 1
            summary["cloud_bytes"] += int(entry.get("bytes_sent") or 0)
            providers.add(f"{entry.get('provider')}:{entry.get('model')}")
        else:
            summary["local_calls"] += 1
    summary["cloud_providers"] = sorted(providers)
    return summary
