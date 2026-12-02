from ai.infrastructure.engine_interface import BaseEngine

class PlannerEngine(BaseEngine):
    name = "planner"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Task planning engine is not installed yet."}
