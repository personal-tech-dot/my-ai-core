import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from urllib.parse import parse_qs

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from ai.engine import answer


class handler(BaseHTTPRequestHandler):
    def _json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.end_headers()

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 16384:
                self._json(413, {"error": "Request is too large."})
                return
            payload = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(payload, dict) or not isinstance(payload.get("prompt", ""), str):
                self._json(400, {"error": "Prompt must be a string."})
                return
            prompt = payload.get("prompt", "").strip()
            if len(prompt) > 4000:
                self._json(400, {"error": "Prompt exceeds 4,000 characters."})
                return
            self._json(200, answer(prompt))
        except json.JSONDecodeError:
            self._json(400, {"error": "Invalid JSON."})
        except Exception as exc:
            self._json(500, {"error": str(exc)})
