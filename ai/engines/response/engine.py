from ai.infrastructure.engine_interface import BaseEngine
class ResponseEngine(BaseEngine):
    name = "response"
    enabled_by_default = True
    def process(self, request, context=None):
        if isinstance(request, dict):
            return {
                "answer": str(request.get("answer", request.get("result", ""))),
                "engine": request.get("engine", "my-ai-core-modular-v1"),
                "tool_used": request.get("tool_used"),
            }
        return {"answer": str(request), "engine": "my-ai-core-modular-v1"}
