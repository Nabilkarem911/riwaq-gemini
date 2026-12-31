#!/usr/bin/env python3
"""Riwaq x Gemini demo server (Python stdlib only).

Run:
    GEMINI_API_KEY=... python3 app.py          # real Gemini reasoning
    RIWAQ_MOCK=1 python3 app.py                # offline mock, no key
Then open http://127.0.0.1:8766
"""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from riwaq_gemini.gemini_client import GeminiError, make_client
from riwaq_gemini.ledger import Ledger
from riwaq_gemini.pipeline import Pipeline

ROOT = Path(__file__).resolve().parent
STATIC = ROOT / "static"
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

try:
    CLIENT = make_client()
    ENGINE_ERROR = None
except GeminiError as exc:
    CLIENT = None
    ENGINE_ERROR = str(exc)

PIPELINE = Pipeline(CLIENT, Ledger(DATA / "ledger.db")) if CLIENT else None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep logs free of task content
        pass

    def _send(self, code: int, body: bytes, content_type: str):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, payload: dict):
        self._send(code, json.dumps(payload, ensure_ascii=False).encode(),
                   "application/json; charset=utf-8")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, (STATIC / "index.html").read_bytes(),
                       "text/html; charset=utf-8")
        elif self.path == "/api/health":
            self._json(200, {
                "ok": PIPELINE is not None,
                "engine": CLIENT.mode if CLIENT else None,
                "model": getattr(CLIENT, "model", None),
                "error": ENGINE_ERROR,
            })
        elif self.path == "/api/ledger":
            if PIPELINE is None:
                self._json(503, {"error": ENGINE_ERROR})
            else:
                self._json(200, {"records": PIPELINE.ledger.all(),
                                 "chain_valid": PIPELINE.ledger.verify()})
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._json(400, {"error": "invalid JSON"})
            return
        if PIPELINE is None:
            self._json(503, {"error": ENGINE_ERROR})
            return
        try:
            if self.path == "/api/run":
                task = str(payload.get("task", "")).strip()
                if not task:
                    self._json(400, {"error": "task is required"})
                    return
                evidence = payload.get("evidence") or {}
                if not isinstance(evidence, dict):
                    evidence = {}
                self._json(200, PIPELINE.run(task, evidence))
            elif self.path == "/api/owner-decide":
                result = PIPELINE.owner_decide(
                    str(payload.get("run_id", "")),
                    bool(payload.get("approve")))
                self._json(200, result)
            else:
                self._json(404, {"error": "not found"})
        except KeyError as exc:
            self._json(404, {"error": str(exc)})
        except GeminiError as exc:
            self._json(502, {"error": str(exc)})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8766"))
    engine = CLIENT.mode if CLIENT else f"unavailable ({ENGINE_ERROR})"
    print(f"Riwaq x Gemini demo on http://127.0.0.1:{port} engine={engine}")
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()
