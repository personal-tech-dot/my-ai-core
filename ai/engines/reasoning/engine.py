from ai.infrastructure.engine_interface import BaseEngine

class ReasoningEngine(BaseEngine):
    name = "reasoning"
    enabled_by_default = True

    def process(self, request, context=None):
        return {
            "answer": (
                "Open-ended reasoning requires an AI model, which is not "
                "available in this offline setup. I can still calculate "
                "arithmetic and provide text statistics."
            ),
            "engine": "offline-reasoning",
        }
