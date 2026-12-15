"""Local vision transport and private inference history."""
import hashlib
import json
import os
from urllib.request import Request, ProxyHandler, HTTPRedirectHandler, build_opener
from urllib.parse import urlsplit
from typing import Protocol


class Vision(Protocol):
    def ask(self, payload: dict) -> str: ...


class DirectOnly(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


class LocalVision:
    def __init__(self, url):
        parsed = urlsplit(url)
        if parsed.scheme != "http" or parsed.netloc not in {
            f"{host}:{parsed.port}" for host in ("127.0.0.1", "localhost", "[::1]")
        } or not parsed.port or parsed.query or parsed.fragment:
            raise ValueError("LOCAL_VLM_URL requiere HTTP local con puerto.")
        self.url = url.rstrip("/") + "/chat/completions"

    def ask(self, payload):
        request = Request(self.url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
        with build_opener(ProxyHandler({}), DirectOnly()).open(request, timeout=180) as response:
            return json.load(response)["choices"][0]["message"]["content"] or ""


def record(folder, provider, model, prompt, size, seed=None):
    event = dict(provider=provider, model=model, image_bytes=size, seed=seed, prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest())
    if os.getenv("SVG_LAB_LOG_PROMPTS") == "1":
        event["prompt"] = prompt
    with (folder / "inference.jsonl").open("a", encoding="utf8") as log:
        print(json.dumps(event, ensure_ascii=False), file=log)


def configured():
    return {key: os.environ[key.upper() + "_MODEL"].strip()
            for key in ("gemini", "anthropic")
            if os.getenv(key.upper() + "_API_KEY", "").strip()
            and os.getenv(key.upper() + "_MODEL", "").strip()}


class CloudVision:
    def __init__(self, provider):
        self.provider = provider
        self.model = configured()[provider]

    def ask(self, payload):
        headers = {"Content-Type": "application/json"}
        key = os.environ[self.provider.upper() + "_API_KEY"].strip()
        if self.provider == "anthropic":
            url = "https://api.anthropic.com/v1/messages"
            headers.update({"x-api-key": key, "anthropic-version": "2023-06-01"})
            for block in payload["messages"][0]["content"]:
                if block["type"] == "image_url":
                    data = block.pop("image_url")["url"].split(",", 1)[1]
                    block.update(type="image", source=dict(type="base64", media_type="image/png", data=data))
        else:
            url = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
            headers["Authorization"] = "Bearer " + key
        request = Request(url, json.dumps(dict(payload, model=self.model)).encode(), headers)
        with build_opener(DirectOnly()).open(request, timeout=240) as response:
            reply = json.load(response)
        if self.provider == "anthropic":
            return "".join(b.get("text", "") for b in reply["content"])
        return reply["choices"][0]["message"]["content"]


def draw(provider, source, folder, prompt):
    import base64
    import io
    from PIL import Image, ImageOps
    client = CloudVision(provider)
    with Image.open(source) as opened:
        picture = ImageOps.exif_transpose(opened).convert("RGBA")
        picture.thumbnail((1600, 1600))
        buffer = io.BytesIO()
        picture.save(buffer, format="PNG")
    record(folder, provider, client.model, prompt, len(buffer.getvalue()))
    encoded = base64.b64encode(buffer.getvalue()).decode()
    return client.ask(dict(max_tokens=8192, messages=[dict(role="user", content=[
        dict(type="image_url", image_url=dict(url="data:image/png;base64," + encoded)),
        dict(type="text", text=prompt)])]))
