import json
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

ROOT = str(Path(__file__).resolve().parent.parent)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from ai.engines.knowledge.engine import KnowledgeEngine
from ai.engines.intent.engine import IntentEngine
from ai.engines.language.engine import LanguageEngine
from ai.engines.reasoning.engine import ReasoningEngine
from ai.engines.response.engine import ResponseEngine
from ai.engines.tools.engine import TOOL_REGISTRY, ToolsCallerEngine


ENGINES = {
    "intent": IntentEngine(),
    "tools_caller": ToolsCallerEngine(),
    "language": LanguageEngine(),
    "reasoning": ReasoningEngine(),
    "response": ResponseEngine(),
    "knowledge": KnowledgeEngine(),
}

ENGINE_INFO = {
    "intent": {
        "description": "Classifies a request so the assistant can choose the right path.",
        "capabilities": ["Intent classification", "Burmese and English prompts"],
        "input": "Text prompt",
        "output": "Intent label",
    },
    "tools_caller": {
        "description": "Runs the local allow-listed tools without external AI services.",
        "capabilities": list(TOOL_REGISTRY),
        "input": "Text prompt or supported tool command",
        "output": "Tool result",
    },
    "language": {
        "description": "Handles language prompts using the configured offline behavior.",
        "capabilities": ["Local knowledge lookup", "Offline response"],
        "input": "Text prompt",
        "output": "Text response",
    },
    "reasoning": {
        "description": "Handles reasoning prompts with the configured local behavior.",
        "capabilities": ["Reasoning intent handling", "Local knowledge lookup"],
        "input": "Text prompt",
        "output": "Text response",
    },
    "knowledge": {
        "description": "Searches the repository's local knowledge JSON files.",
        "capabilities": ["Keyword and phrase lookup", "Knowledge source attribution"],
        "input": "Text prompt",
        "output": "Match status, answer, and source",
    },
    "response": {
        "description": "Formats engine results into a consistent assistant response.",
        "capabilities": ["Response formatting"],
        "input": "Engine result",
        "output": "Formatted response",
    },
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
            info = ENGINE_INFO[name]
            engines.append({
                "name": name,
                "enabled": bool(config.get(name, {}).get("enabled", engine.enabled_by_default)),
                "version": engine.version,
                **info,
            })
        self._json(200, {"engines": engines})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 16384:
                self._json(413, {"error": "Request is too large."})
                return
            payload = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(payload, dict):
                self._json(400, {"error": "Invalid request."})
                return
            name = payload.get("engine", "")
            request = payload.get("request", "")
            if not isinstance(name, str) or not isinstance(request, str):
                self._json(400, {"error": "Engine and request must be strings."})
                return
            name = name.strip()
            request = request.strip()
            engine = ENGINES.get(name)
            if engine is None:
                self._json(404, {"error": "Engine not found."})
                return
            if not request:
                self._json(400, {"error": "Request is required."})
                return
            config = json.loads((Path(ROOT) / "config" / "engines.json").read_text(encoding="utf-8"))
            if not config.get(name, {}).get("enabled", engine.enabled_by_default):
                self._json(409, {"error": "Engine is disabled."})
                return
            engine_request = {"answer": request} if name == "response" else request
            result = engine.process(engine_request, {})
            self._json(200, {"engine": name, "request": request, "result": result})
        except json.JSONDecodeError:
            self._json(400, {"error": "Invalid JSON."})
        except Exception as exc:
            self._json(500, {"error": str(exc)})
