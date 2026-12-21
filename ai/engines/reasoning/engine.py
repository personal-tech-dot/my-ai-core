from ai.infrastructure.engine_interface import BaseEngine
from ai.infrastructure.anthropic_client import generate_text

class ReasoningEngine(BaseEngine):
    name = "reasoning"
    enabled_by_default = True

    def process(self, request, context=None):
        prompt = request.get("prompt", "") if isinstance(request, dict) else request
        answer = generate_text(
            prompt,
            "You are a careful reasoning assistant. Analyze the problem, verify "
            "important assumptions, and give the user a concise, well-supported answer.",
        )
        return {"answer": answer, "engine": "anthropic-reasoning"}
