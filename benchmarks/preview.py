"""Local research preview. Serves one generated report and a bounded JSON evaluator."""

import argparse
import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from clarion_engine import ClarificationEngine
from clarion_engine.cli import evaluate, parse

REPORT = Path(__file__).resolve().parents[1] / "docs/results/explorer.html"


class Handler(BaseHTTPRequestHandler):
    def setup(self) -> None:
        super().setup()
        self.connection.settimeout(5)

    def respond(self, code: int, payload: bytes, mime: str = "application/json") -> None:
        self.send_response(code)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def local(self) -> bool:
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        return self.headers.get("Host") in hosts and self.headers.get("Origin") in {
            None,
            *(f"http://{h}" for h in hosts),
        }

    def do_GET(self) -> None:
        if self.local() and self.path == "/":
            self.respond(200, REPORT.read_bytes(), "text/html")
        else:
            self.respond(404, b'{"error":"unknown route"}')

    def do_POST(self) -> None:
        if not self.local() or self.path not in ("/v1/analyze", "/v1/ask"):
            self.respond(404, b'{"error":"unknown route"}')
            return
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if (
                not 0 < size <= 16384
                or self.headers.get_content_type() != "application/json"
                or "Transfer-Encoding" in self.headers
            ):
                raise ValueError
            body = json.loads(self.rfile.read(size))
            if self.path == "/v1/ask":
                if not isinstance(body, dict) or body.keys() - {"request", "reply"}:
                    raise ValueError
                result = dict(schema=1, **asdict(ClarificationEngine().evaluate(**body)))
            else:
                request = parse(body["request"])
                if len(request.options) > 16:
                    raise ValueError
                result = evaluate(request, body.get("policy", "progressive"))
            payload = json.dumps(result, allow_nan=False).encode()
        except (AttributeError, ValueError, KeyError, TypeError, OverflowError, RecursionError):
            self.respond(400, b'{"error":"invalid request or unsupported policy"}')
            return
        self.respond(200, payload)


def server(port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    with server(parser.parse_args().port) as app:
        print(f"Open http://127.0.0.1:{app.server_port}/ and stop with Ctrl+C")
        try:
            app.serve_forever()
        except KeyboardInterrupt:
            pass
