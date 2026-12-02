"""Loads config and safely dispatches requests to engines."""
import json
from pathlib import Path
from ai.infrastructure.engine_registry import EngineRegistry

class EngineManager:
    def __init__(self, config_path="config/engines.json"):
        self.registry = EngineRegistry()
        self.config = {}
        path = Path(config_path)
        if path.exists():
            self.config = json.loads(path.read_text(encoding="utf-8"))

    def register(self, engine):
        self.registry.register(engine)

    def initialize(self):
        for status in self.registry.list():
            engine = self.registry.get(status["name"])
            cfg = self.config.get(engine.name, {})
            engine.enabled = cfg.get("enabled", engine.enabled_by_default)
            if engine.enabled:
                engine.initialize(cfg)

    def run(self, name, request, context=None):
        engine = self.registry.get(name)
        if engine is None:
            return {"success": False, "error": "Engine not registered: " + name}
        if not getattr(engine, "enabled", engine.enabled_by_default):
            return {"success": False, "error": "Engine disabled: " + name}
        try:
            result = engine.process(request, context or {})
            if isinstance(result, dict):
                return {"success": True, **result}
            return {"success": True, "result": result}
        except Exception as exc:
            return {"success": False, "error": str(exc), "engine": name}

    def status(self):
        return self.registry.list()
