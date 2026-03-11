import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from predictor import calculate_strategy

ROOT = Path(__file__).parent


class Handler(BaseHTTPRequestHandler):
    def _send(self, status: int, content: bytes, content_type: str):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            path = "/templates/index.html"
        elif path.startswith("/static/"):
            pass
        else:
            self._send(404, b"Not Found", "text/plain")
            return

        file_path = ROOT / path.lstrip("/")
        if not file_path.exists() or not file_path.is_file():
            self._send(404, b"Not Found", "text/plain")
            return

        mime = "text/plain"
        if file_path.suffix == ".html":
            mime = "text/html"
        elif file_path.suffix == ".css":
            mime = "text/css"
        elif file_path.suffix == ".js":
            mime = "application/javascript"

        self._send(200, file_path.read_bytes(), mime)

    def do_POST(self):
        if urlparse(self.path).path != "/api/predict":
            self._send(404, b"Not Found", "text/plain")
            return

        size = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(size)
        payload = json.loads(raw.decode("utf-8") or "{}")
        result = calculate_strategy(payload)
        self._send(200, json.dumps(result).encode("utf-8"), "application/json")


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", 5000), Handler)
    print("Serving on http://0.0.0.0:5000")
    server.serve_forever()
