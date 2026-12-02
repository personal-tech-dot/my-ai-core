from ai.infrastructure.engine_interface import BaseEngine

class SummarizerEngine(BaseEngine):
    name = "summarizer"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Summarization engine is not installed yet."}
