from ai.infrastructure.engine_interface import BaseEngine
class ResponseEngine(BaseEngine):
    name = "response"
    enabled_by_default = True
    def process(self, request, context=None):
        if isinstance(request, dict):
            response = {
                "answer": str(request.get("answer", request.get("result", ""))),
                "engine": request.get("engine", "my-ai-core-modular-v1"),
                "tool_used": request.get("tool_used"),
            }
            if "knowledge_source" in request:
                response["knowledge_source"] = request["knowledge_source"]
            return response
        return {"answer": str(request), "engine": "my-ai-core-modular-v1"}
