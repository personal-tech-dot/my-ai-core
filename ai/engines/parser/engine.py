from ai.infrastructure.engine_interface import BaseEngine

class ParserEngine(BaseEngine):
    name = "parser"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Structured data parser engine is not installed yet."}
