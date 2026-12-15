"""Common types for vision-language model (VLM) providers.

A provider takes one or more images plus a prompt and returns text. Local
providers (llama.cpp, Ollama, LM Studio, vLLM) and cloud providers (OpenAI,
Anthropic, Gemini) share this interface, so the rest of the app never needs to
know which one it is talking to. Only the standard library and Pillow are used.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import socket
import time
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


urlopen = build_opener(ProxyHandler({}), NoRedirect()).open

from . import audit


class ProviderError(RuntimeError):
    """A provider call failed (network, HTTP error, malformed reply)."""


class CloudNotAllowed(ProviderError):
    """A cloud call was attempted without consent or while cloud is disabled."""


class NoJudgeAvailable(ProviderError):
    """No provider can act as judge under the current settings."""


class ConfigError(ProviderError):
    """The provider configuration is invalid."""


@dataclass(frozen=True)
class EncodedImage:
    data: bytes
    mime: str

    @property
    def b64(self) -> str:
        return base64.b64encode(self.data).decode("ascii")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.data).hexdigest()


def encode_image(
    path: Path, max_side: int = 1600, max_bytes: int = 4_500_000
) -> EncodedImage:
    """Return a PNG of the image, no larger than ``max_side`` px per side.

    Same preprocessing the app always used for Qwen (EXIF transpose, RGBA,
    LANCZOS thumbnail). If the PNG is still larger than ``max_bytes`` the image
    is scaled down further, because several cloud APIs cap image size.
    """
    from PIL import Image, ImageOps

    with Image.open(path) as opened:
        picture = ImageOps.exif_transpose(opened).convert("RGBA")
    side = max_side
    while True:
        work = picture.copy()
        work.thumbnail((side, side), Image.Resampling.LANCZOS)
        buffer = io.BytesIO()
        work.save(buffer, format="PNG")
        if buffer.tell() <= max_bytes or side <= 256:
            return EncodedImage(buffer.getvalue(), "image/png")
        side = int(side * 0.75)


@dataclass(frozen=True)
class CallParams:
    max_tokens: int
    temperature: float | None
    seed: int | None
    system: str | None
    json_mode: str  # "none" | "object" | "schema"
    schema: dict | None


class VisionLLM:
    """Base class. Subclasses implement ``_complete`` and ``ready``."""

    kind = "base"

    def __init__(self, spec: "Any") -> None:  # spec: config.ProviderSpec
        self.spec = spec
        self.name: str = spec.name
        self.model: str = spec.model
        self.is_cloud: bool = spec.is_cloud
        self.backoff: tuple[float, ...] = (1.0, 3.0) if spec.is_cloud else ()

    # -- public API ---------------------------------------------------------
    def ready(self) -> bool:  # pragma: no cover - overridden
        raise NotImplementedError

    def ask(
        self,
        images: Sequence[Path],
        prompt: str,
        *,
        max_tokens: int = 1024,
        temperature: float | None = None,
        seed: int | None = None,
        system: str | None = None,
        schema: dict | None = None,
        audit_dir: Path | None = None,
        default_temperature: float | None = 0.2,
        default_seed: int | None = None,
    ) -> str:
        """Send ``images`` and ``prompt``; return the reply text.

        A seed is always chosen (``seed`` > ``default_seed`` > random) and written
        to the audit log, so any call can be replayed later. Providers that
        ignore seeds (Anthropic) still log it, flagged as unsupported.
        """
        encoded = [encode_image(Path(p), self.spec.max_image_side) for p in images]
        chosen_seed = seed if seed is not None else default_seed
        if chosen_seed is None:
            chosen_seed = uuid.uuid4().int % 2_147_483_647
        params = CallParams(
            max_tokens=max_tokens,
            temperature=temperature if temperature is not None else default_temperature,
            seed=chosen_seed,
            system=system,
            json_mode=self.spec.json_mode,
            schema=schema,
        )
        started = time.monotonic()
        error: str | None = None
        reply = ""
        try:
            reply = self._complete(encoded, prompt, params)
            return reply
        except Exception as exc:
            error = f"{type(exc).__name__}: {exc}"[:500]
            raise
        finally:
            if audit_dir is not None:
                audit.record(
                    audit_dir,
                    provider=self.name,
                    kind=self.kind,
                    model=self.model,
                    is_cloud=self.is_cloud,
                    prompt=prompt,
                    system=system,
                    images=[(img.sha256, len(img.data), img.mime) for img in encoded],
                    params={
                        "max_tokens": params.max_tokens,
                        "temperature": params.temperature,
                        "seed": params.seed,
                        "seed_supported": self.supports_seed,
                    },
                    response=reply,
                    elapsed=time.monotonic() - started,
                    error=error,
                )

    supports_seed = True

    # -- to implement -------------------------------------------------------
    def _complete(
        self, images: list[EncodedImage], prompt: str, params: CallParams
    ) -> str:
        raise NotImplementedError

    # -- helpers ------------------------------------------------------------
    def _api_key(self) -> str | None:
        import os

        env = self.spec.api_key_env
        return (os.environ.get(env, "").strip() or None) if env else None

    def _post_json(self, url: str, payload: dict, headers: dict[str, str]) -> dict:
        body = json.dumps(payload).encode("utf-8")
        attempts = len(self.backoff) + 1
        last: Exception | None = None
        for attempt in range(attempts):
            request = Request(url, data=body, headers=headers, method="POST")
            try:
                with urlopen(request, timeout=self.spec.timeout) as response:
                    return json.loads(response.read())
            except HTTPError as exc:
                detail = exc.read(1200).decode("utf-8", errors="replace")
                retryable = exc.code in (408, 429) or exc.code >= 500
                last = ProviderError(
                    f"{self.name} respondió HTTP {exc.code}: {_scrub(detail, headers)}"
                )
                if not retryable:
                    raise last from exc
            except (URLError, socket.timeout, TimeoutError, ConnectionError) as exc:
                reason = getattr(exc, "reason", exc)
                last = ProviderError(f"No se pudo conectar con {self.name}: {reason}")
            except ValueError as exc:
                raise ProviderError(
                    f"{self.name} devolvió una respuesta que no es JSON."
                ) from exc
            if attempt < attempts - 1:
                time.sleep(self.backoff[attempt])
        assert last is not None
        raise last

    def _get_ok(
        self, url: str, headers: dict[str, str] | None = None, timeout: float = 2.0
    ) -> bool:
        try:
            with urlopen(
                Request(url, headers=headers or {}, method="GET"), timeout=timeout
            ) as response:
                return 200 <= response.status < 300
        except Exception:
            return False


def _scrub(text: str, headers: dict[str, str]) -> str:
    """Remove credential values from an error body before it is shown or logged."""
    for value in headers.values():
        token = value.replace("Bearer ", "").strip()
        if len(token) >= 8:
            text = text.replace(token, "***")
    return text[:600]
