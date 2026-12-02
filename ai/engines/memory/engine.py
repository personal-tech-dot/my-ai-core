from ai.infrastructure.engine_interface import BaseEngine

class MemoryEngine(BaseEngine):
    name = "memory"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Persistent memory engine is not installed yet."}
