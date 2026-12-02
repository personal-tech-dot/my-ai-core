from ai.infrastructure.engine_interface import BaseEngine

class ReasoningEngine(BaseEngine):
    name = "reasoning"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Reasoning engine is not installed yet."}
