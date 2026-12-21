from ai.infrastructure.engine_interface import BaseEngine
from ai.infrastructure.anthropic_client import generate_text

class LanguageEngine(BaseEngine):
    name = "language"
    enabled_by_default = True

    def process(self, request, context=None):
        prompt = request.get("prompt", "") if isinstance(request, dict) else request
        answer = generate_text(
            prompt,
            "You are a helpful assistant. Answer clearly and honestly. "
            "Do not claim to perform actions you cannot perform.",
        )
        return {"answer": answer, "engine": "anthropic-language"}
