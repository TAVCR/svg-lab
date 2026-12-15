"""Shared test helpers: a tiny scripted HTTP server and a sample image."""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from PIL import Image


class FakeServer:
    """Records requests and replies with queued (status, body) pairs per path."""

    def __init__(self):
        self.requests: list[dict] = []
        self.replies: dict[str, list[tuple[int, dict | str]]] = {}
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _serve(self, method):
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                outer.requests.append(
                    {
                        "method": method,
                        "path": self.path,
                        "headers": {k.lower(): v for k, v in self.headers.items()},
                        "json": json.loads(body) if body else None,
                    }
                )
                queue = (
                    outer.replies.get(self.path.split("?")[0])
                    or outer.replies.get("*")
                    or [(404, {})]
                )
                status, payload = queue.pop(0) if len(queue) > 1 else queue[0]
                data = (
                    payload.encode()
                    if isinstance(payload, str)
                    else json.dumps(payload).encode()
                )
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self):
                self._serve("POST")

            def do_GET(self):
                self._serve("GET")

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        self.thread = threading.Thread(
            target=lambda: self.httpd.serve_forever(poll_interval=0.01), daemon=True
        )

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.httpd.shutdown()
        self.httpd.server_close()


def sample_image(folder: Path, name: str = "logo.png") -> Path:
    path = Path(folder) / name
    image = Image.new("RGBA", (64, 32), (255, 255, 255, 0))
    for x in range(8, 40):
        for y in range(8, 24):
            image.putpixel((x, y), (20, 60, 200, 255))
    image.save(path)
    return path
