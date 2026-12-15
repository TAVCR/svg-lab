"""Anthropic Messages API (cloud)."""

from __future__ import annotations

from .base import CallParams, EncodedImage, ProviderError, VisionLLM

API_VERSION = "2023-06-01"


class Anthropic(VisionLLM):
    kind = "anthropic"
    supports_seed = False  # the Messages API has no seed parameter

    def ready(self) -> bool:
        return bool(self._api_key())

    def _complete(
        self, images: list[EncodedImage], prompt: str, params: CallParams
    ) -> str:
        key = self._api_key()
        if not key:
            raise ProviderError(
                f"Falta la variable de entorno {self.spec.api_key_env or '(api_key_env)'} para {self.name}."
            )
        content: list[dict] = [
            {
                "type": "image",
                "source": {"type": "base64", "media_type": img.mime, "data": img.b64},
            }
            for img in images
        ]
        content.append({"type": "text", "text": prompt})
        payload: dict = {
            "model": self.model,
            "max_tokens": params.max_tokens,
            "messages": [{"role": "user", "content": content}],
        }
        if params.system:
            payload["system"] = params.system
        if params.temperature is not None and self.spec.send_temperature:
            payload["temperature"] = params.temperature
        payload.update(self.spec.extra_body)
        headers = {
            "Content-Type": "application/json",
            "x-api-key": key,
            "anthropic-version": API_VERSION,
        }
        data = self._post_json(f"{self.spec.base_url}/v1/messages", payload, headers)
        blocks = data.get("content")
        if not isinstance(blocks, list):
            raise ProviderError(f"{self.name} devolvió una respuesta sin contenido.")
        return "".join(
            b.get("text", "")
            for b in blocks
            if isinstance(b, dict) and b.get("type") == "text"
        )
