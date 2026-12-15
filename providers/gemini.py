"""Google Gemini ``generateContent`` API (cloud)."""

from __future__ import annotations

from urllib.parse import quote

from .base import CallParams, EncodedImage, ProviderError, VisionLLM


class Gemini(VisionLLM):
    kind = "gemini"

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
        parts: list[dict] = [
            {"inline_data": {"mime_type": img.mime, "data": img.b64}} for img in images
        ]
        parts.append({"text": prompt})
        config: dict = {"maxOutputTokens": params.max_tokens}
        if params.temperature is not None and self.spec.send_temperature:
            config["temperature"] = params.temperature
        if params.seed is not None:
            config["seed"] = params.seed
        if params.json_mode != "none":
            config["responseMimeType"] = "application/json"
        payload: dict = {
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": config,
        }
        if params.system:
            payload["systemInstruction"] = {"parts": [{"text": params.system}]}
        payload.update(self.spec.extra_body)
        headers = {"Content-Type": "application/json", "x-goog-api-key": key}
        url = f"{self.spec.base_url}/v1beta/models/{quote(self.model, safe='')}:generateContent"
        data = self._post_json(url, payload, headers)
        block = (data.get("promptFeedback") or {}).get("blockReason")
        if block:
            raise ProviderError(f"{self.name} bloqueó la solicitud ({block}).")
        try:
            parts_out = data["candidates"][0]["content"]["parts"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                f"{self.name} devolvió una respuesta sin contenido."
            ) from exc
        return "".join(p.get("text", "") for p in parts_out if isinstance(p, dict))
