"""Serve the latest static browser build on loopback with same-origin network restrictions."""
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PREVIEW = Path(__file__).resolve().parents[2] / "tmp/browser-preview"


class PreviewHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        version = (PREVIEW / "current.txt").read_text(encoding="utf-8").strip()
        super().__init__(*args, directory=str(PREVIEW / version), **kwargs)

    def end_headers(self):
        self.send_header("Content-Security-Policy", "default-src 'self'; connect-src 'self'; "
                         "script-src 'self' 'unsafe-inline' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; "
                         "worker-src 'self'; img-src 'self' data:; object-src 'none'; form-action 'none'")
        cache = "public, max-age=31536000, immutable" if self.path.startswith("/engine/") else "no-cache"
        self.send_header("Cache-Control", cache)
        super().end_headers()


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8796), PreviewHandler).serve_forever()
