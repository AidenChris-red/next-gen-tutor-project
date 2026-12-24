"""Single-user loopback UI. No server-side document or session storage."""

import base64
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from . import lesson, material, study
from .render import render


def handle(req):
    pages = material.parse(req["name"], base64.b64decode(req["data"], validate=True))
    if req["mode"] == "inspect":
        return {"pages": [p[:85] or "⚠ OCR" for p in pages]}
    selected = material.scope(pages, req["pages"])
    if req["mode"] == "worked":
        docs = lesson.worked(selected, req["level"], req["lang"], int(req["count"]))
    elif req["mode"] == "lookup":
        docs = lesson.lookup(selected, req["focus"], req["lang"], int(req["count"]))
    else:
        docs = study.pack(
            selected,
            req["mode"],
            req["level"],
            req["lang"],
            int(req["count"]),
            req["focus"],
        )
    return {
        "docs": {
            k: {
                "preview": "\n".join(lines),
                "bytes": base64.b64encode(render(lines, req["format"])).decode(),
            }
            for k, lines in docs.items()
        }
    }


class Handler(BaseHTTPRequestHandler):
    timeout = 20

    def log_message(self, *args):
        pass

    def reply(self, status, data, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if not self.allowed() or self.path not in ("/", "/app.js"):
            return self.reply(404, b"{}")
        script = self.path == "/app.js"
        self.reply(
            200,
            Path(__file__).with_name("app.js" if script else "index.html").read_bytes(),
            "text/javascript" if script else "text/html",
        )

    def do_POST(self):
        if (
            not self.allowed()
            or self.path != "/study"
            or self.headers.get("Origin") != "http://" + self.headers["Host"]
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.reply(403, b"{}")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 15 * 1024 * 1024:
                raise ValueError("10 MiB max")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or not all(
                isinstance(v, str) for v in data.values()
            ):
                raise ValueError("JSON")
            self.reply(200, json.dumps(handle(data)).encode())
        except (ValueError, KeyError, TypeError, RecursionError, OverflowError):
            self.reply(
                400,
                json.dumps(
                    {"error": "입력, 범위 또는 문서 확인 · Check input, range or OCR"}
                ).encode(),
            )
        except (RuntimeError, OSError, ImportError):
            self.reply(500, b'{"error":"Export failed"}')


def serve():
    with HTTPServer(("127.0.0.1", 8765), Handler) as http:
        print("http://127.0.0.1:8765")
        http.serve_forever()
