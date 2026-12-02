from ai.infrastructure.engine_interface import BaseEngine

class TranslatorEngine(BaseEngine):
    name = "translator"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Translation engine is not installed yet."}
