from ai.infrastructure.engine_interface import BaseEngine

class ReaderEngine(BaseEngine):
    name = "reader"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Web/document reader engine is not installed yet."}
