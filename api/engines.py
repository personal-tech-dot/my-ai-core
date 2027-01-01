import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = str(Path(__file__).resolve().parent.parent)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from ai.engines.intent.engine import IntentEngine
from ai.engines.language.engine import LanguageEngine
from ai.engines.reasoning.engine import ReasoningEngine
from ai.engines.tools.engine import ToolsCallerEngine
from ai.engines.response.engine import ResponseEngine


ENGINES = {
    "intent": IntentEngine(),
    "tools_caller": ToolsCallerEngine(),
    "language": LanguageEngine(),
    "reasoning": ReasoningEngine(),
    "response": ResponseEngine(),
}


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
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        config_path = Path(ROOT) / "config" / "engines.json"
        config = json.loads(config_path.read_text(encoding="utf-8"))
        engines = []
        for name, engine in ENGINES.items():
            engines.append({
                "name": name,
                "enabled": bool(config.get(name, {}).get("enabled", engine.enabled_by_default)),
                "description": engine.__class__.__doc__.strip().splitlines()[0] if engine.__class__.__doc__ else "",
            })
        if "tools" in parse_qs(urlparse(self.path).query):
            tools = []
            for name in ToolsCallerEngine.TOOL_REGISTRY if hasattr(ToolsCallerEngine, "TOOL_REGISTRY") else {}:
                tools.append(name)
            self._json(200, {"tools": tools})
            return
        self._json(200, {"engines": engines})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            name = str(payload.get("engine", "")).strip()
            request = str(payload.get("request", "")).strip()
            engine = ENGINES.get(name)
            if engine is None:
                self._json(404, {"error": "Engine not found."})
                return
            config = json.loads((Path(ROOT) / "config" / "engines.json").read_text(encoding="utf-8"))
            if not config.get(name, {}).get("enabled", engine.enabled_by_default):
                self._json(409, {"error": "Engine is disabled."})
                return
            result = engine.process(request, {})
            self._json(200, {"engine": name, "request": request, "result": result})
        except json.JSONDecodeError:
            self._json(400, {"error": "Invalid JSON."})
        except Exception as exc:
            self._json(500, {"error": str(exc)})
