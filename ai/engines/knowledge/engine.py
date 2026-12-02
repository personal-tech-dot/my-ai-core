from ai.infrastructure.engine_interface import BaseEngine

class KnowledgeEngine(BaseEngine):
    name = "knowledge"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Knowledge retrieval engine is not installed yet."}
