"""Single-user loopback UI. No server-side document or session storage."""

import base64
import json
import subprocess
import sys
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import deck, lesson, material, study
from .render import render

ASSETS = {
    "/": ("index.html", "text/html"),
    "/pad.js": ("pad.js", "text/javascript"),
    "/icons.js": ("icons.js", "text/javascript"),
    "/motion.svg": ("motion.svg", "image/svg+xml"),
    "/grain.svg": ("grain.svg", "image/svg+xml"),
    "/notation.js": ("notation.js", "text/javascript"),
    "/math.js": ("vendor/math.js", "text/javascript"),
    "/app.js": ("app.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
    "/reference.js": ("reference.js", "text/javascript"),
    "/book.svg": ("book.svg", "image/svg+xml"),
    "/math-key": ("../examples/typography/teacher.txt", "text/plain"),
    "/math-sample": ("../examples/typography/student.txt", "text/plain"),
    "/sample": ("../examples/mechanics.md", "text/plain"),
}


def check_answer(req):
    if any(len(value) > 1000 for value in req.values()):
        raise ValueError("answer too long")
    card = study.Card(int(req["page"]), req["quote"], req["prompt"], req["answer"])
    ok, feedback = study.grade(card, req["response"], req["lang"])
    return {"ok": ok, "feedback": feedback}


class InputError(ValueError):
    """A safe, actionable error message for the study desk."""


def render_page(req):
    page = int(req["page"])
    data = base64.b64decode(req["data"], validate=True)
    if not (
        1 <= page <= 300 and len(data) <= material.LIMIT and data.startswith(b"%PDF-")
    ):
        raise InputError("PDF와 쪽 번호를 확인하세요.")
    try:
        png = subprocess.run(
            [
                sys.executable,
                "-I",
                Path(__file__).with_name("pdftext.py"),
                "--page",
                str(page),
            ],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=12,
            check=True,
        ).stdout
    except subprocess.SubprocessError:
        raise InputError(
            "PDF 이미지가 없습니다. Poppler 설치 및 문서 권한을 확인하세요."
        ) from None
    return {"png": base64.b64encode(png).decode()}


def calculate(req):
    from .stem import solve

    try:
        if req.get("steps", "").strip():
            from .diagnosis import diagnose

            return {
                "steps": diagnose(
                    req["problem"],
                    req["steps"],
                    req["lang"],
                    req.get("retry", ""),
                    hint=req.get("hint", "yes") == "yes",
                    points=int(req.get("points", "2")),
                    partial=int(req.get("partial", "1")),
                )
            }
        explanation = solve(
            req["problem"],
            req["level"],
            req["lang"],
            req.get("hint") == "yes",
            req.get("answer") or None,
        )
    except ValueError as error:
        raise InputError(str(error)) from None
    return {"steps": explanation}


def handle(req):
    data = base64.b64decode(req["data"], validate=True)
    if data.startswith("# OCR · page ".encode()) and b"UNVERIFIED" in data[:200]:
        raise InputError("원본과 대조해 OCR 오류를 수정한 후 첫 줄의 경고를 지우세요.")
    try:
        pages = material.parse(req["name"], data)
    except ValueError:
        raise InputError(
            "추출 실패 · PDF, PPTX, UTF-8 TXT 또는 MD를 선택하세요. 스캔 문서는 OCR이 필요합니다."
        ) from None
    if req["mode"] == "inspect":
        return {
            "texts": pages,
            "pages": [p[:100] or "⚠ OCR" for p in pages],
            "warnings": [i for i, p in enumerate(pages, 1) if "�" in p or not p],
        }
    selected = material.scope(pages, req["pages"])
    if req["lang"] not in ("ko", "en") or not 1 <= int(req["count"]) <= 50:
        raise ValueError("options")
    if req["mode"] in ("recall", "deck"):
        cards = study.cards(selected, req["level"], req["focus"])[: int(req["count"])]
        if not cards:
            raise InputError(
                "문제에 쓸 문장이 없습니다. 핵심어를 지우거나 범위를 넓혀 보세요."
            )
        if req["mode"] == "recall":
            return {"cards": [asdict(card) for card in cards]}
        return {
            "docs": {
                "cards": {
                    "preview": "\n".join(c.prompt for c in cards),
                    "bytes": base64.b64encode(deck.export(cards)).decode(),
                }
            }
        }
    if req["mode"] == "sheet":
        rows = "\n".join(selected.values()).strip().splitlines()
        if len(rows) > 300 or sum(map(len, rows)) > 30000:
            raise InputError("최대 300줄, 3만 자 / Select fewer pages")
        docs = {
            "student": rows,
            "teacher": ["교사용 해설" if req["lang"] == "ko" else "Teacher notes"],
        }
    elif req["mode"] == "paper":
        from .exam import report

        docs = report(selected, req["lang"], int(req["count"]))
    elif req["mode"] == "worked":
        try:
            docs = lesson.worked(selected, req["level"], req["lang"], int(req["count"]))
        except ValueError:
            raise InputError(
                "지원하는 독립 수식이 없습니다. 교재 보기에서 식을 직접 입력해 보세요."
            ) from None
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
    return documents(docs, req["format"])


def revise(req):
    docs = {}
    for role in ("student", "teacher"):
        text = req[role]
        rows = text.strip().splitlines()
        if (
            not rows
            or len(text) > 30000
            or len(rows) > 300
            or any(len(row) > 1200 or not row.isprintable() for row in rows)
        ):
            raise InputError(
                "제목과 본문을 확인하세요. 각 문서 최대 300줄, 3만 자입니다."
            )
        docs[role] = rows
    return documents(docs, req["format"], edited=True)


def documents(docs, fmt, edited=False):
    from .typesetting import Sheet, reading_rows

    result = {}
    for role, lines in docs.items():
        sheet = Sheet(lines[1:], fmt) if fmt != "md" else None
        result[role] = {
            "preview": "\n".join(lines),
            "typeset": [
                [{"raw": lines[0]}],
                *(
                    [list(sheet.preview(line)) for line in lines[1:]]
                    if sheet
                    else reading_rows(lines[1:])
                ),
            ],
            "bytes": base64.b64encode(
                render(lines, fmt, role=role, edited=edited, sheet=sheet)
            ).decode(),
        }
    return {"docs": result}


class Handler(BaseHTTPRequestHandler):
    profile = "local"
    scheme = "http"

    def origin(self):
        return self.scheme + "://" + self.headers["Host"]

    timeout = 20

    def log_message(self, *args):
        pass

    def reply(self, status, data, mime="application/json"):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self'; img-src 'self' blob: data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def allowed(self):
        return self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"

    def do_GET(self):
        if not self.allowed() or self.path not in ASSETS:
            return self.reply(404, b"{}")
        filename, mime = ASSETS[self.path]
        data = (Path(__file__).parent / filename).read_bytes()
        if self.path == "/" and self.profile != "local":
            data = (
                data.decode()
                .replace(
                    '<html lang="ko">', f'<html lang="ko" data-hosted="{self.profile}">'
                )
                .replace("로컬 학습", "개인 서버 학습")
                .replace(
                    "답안과 필기는 이 탭에서만 유지됩니다.",
                    "검산 입력과 교재는 개인 서버에서 처리됩니다. 개인 정보와 제3자 교재는 로컬판만 사용하세요.",
                )
                .encode()
            )
        self.reply(200, data, mime)

    def do_POST(self):
        handlers = {
            "/study": handle,
            "/check": check_answer,
            "/calculate": calculate,
            "/page": render_page,
            "/revise": revise,
        }
        if self.profile == "local" and self.path == "/steps-photo":
            from .photo import transcribe

            handlers[self.path] = transcribe
        if (
            not self.allowed()
            or self.path not in handlers
            or self.headers.get("Origin") != self.origin()
            or self.headers.get("Content-Type") != "application/json"
        ):
            return self.reply(403, b"{}")
        try:
            size = int(self.headers.get("Content-Length", "0"))
            limit = 32768 if self.path in ("/check", "/calculate") else 23 * 1024 * 1024
            if self.profile == "vercel":
                limit = min(limit, 4000000)
            if not 0 < size <= limit:
                raise ValueError("16 MiB max")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict) or not all(
                isinstance(v, str) for v in data.values()
            ):
                raise ValueError("JSON")
            if self.profile == "vercel" and "format" in data and data["format"] != "md":
                raise InputError("Use local export for PDF or Word")
            payload = handlers[self.path](data)
            if self.path == "/calculate":
                from .typesetting import coaching_lines, reading_rows

                payload["lines"] = reading_rows(
                    coaching_lines(payload["steps"], data["lang"])
                )
            response = json.dumps(payload, ensure_ascii=False).encode()
            if self.profile == "vercel" and len(response) > 4000000:
                raise InputError("쪽 범위를 줄여 주세요.")
            self.reply(200, response)
        except InputError as error:
            self.reply(400, json.dumps({"error": str(error)}).encode())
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
    with ThreadingHTTPServer(("127.0.0.1", 8765), Handler) as http:
        print("http://127.0.0.1:8765")
        http.serve_forever()
