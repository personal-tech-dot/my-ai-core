from ai.infrastructure.engine_interface import BaseEngine

class LanguageEngine(BaseEngine):
    name = "language"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Language understanding engine is not installed yet."}
