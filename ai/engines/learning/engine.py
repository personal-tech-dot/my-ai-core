from ai.infrastructure.engine_interface import BaseEngine

class LearningEngine(BaseEngine):
    name = "learning"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Learning/feedback engine is not installed yet."}
