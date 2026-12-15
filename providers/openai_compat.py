"""OpenAI-compatible chat completions.

One class covers llama.cpp's ``llama-server``, Ollama (``/v1``), LM Studio, vLLM
and OpenAI itself: they all accept ``POST {base}/chat/completions`` with
``image_url`` content parts. Only ``url`` and ``model`` change.
"""

from __future__ import annotations

from .base import CallParams, EncodedImage, ProviderError, VisionLLM


class OpenAICompatible(VisionLLM):
    kind = "openai-compat"

    def ready(self) -> bool:
        headers = {}
        key = self._api_key()
        if key:
            headers["Authorization"] = f"Bearer {key}"
        if self.is_cloud:
            return bool(key)
        return self._get_ok(f"{self.spec.base_url}/models", headers)

    def _complete(
        self, images: list[EncodedImage], prompt: str, params: CallParams
    ) -> str:
        content: list[dict] = [
            {
                "type": "image_url",
                "image_url": {"url": f"data:{img.mime};base64,{img.b64}"},
            }
            for img in images
        ]
        content.append({"type": "text", "text": prompt})
        messages: list[dict] = []
        if params.system:
            messages.append({"role": "system", "content": params.system})
        messages.append({"role": "user", "content": content})
        payload: dict = {
            "model": self.model,
            "messages": messages,
            self.spec.token_param: params.max_tokens,
        }
        if params.temperature is not None and self.spec.send_temperature:
            payload["temperature"] = params.temperature
        if params.seed is not None:
            payload["seed"] = params.seed
        if params.json_mode == "object":
            payload["response_format"] = {"type": "json_object"}
        elif params.json_mode == "schema" and params.schema:
            payload["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "reply",
                    "schema": params.schema,
                    "strict": True,
                },
            }
        payload.update(self.spec.extra_body)

        headers = {"Content-Type": "application/json"}
        key = self._api_key()
        if self.is_cloud and not key:
            raise ProviderError(
                f"Falta la variable de entorno {self.spec.api_key_env or '(api_key_env)'} para {self.name}."
            )
        if key:
            headers["Authorization"] = f"Bearer {key}"
        data = self._post_json(
            f"{self.spec.base_url}/chat/completions", payload, headers
        )
        try:
            message = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                f"{self.name} devolvió una respuesta sin contenido."
            ) from exc
        if isinstance(message, list):
            message = "".join(
                part.get("text", "") for part in message if isinstance(part, dict)
            )
        return message or ""
