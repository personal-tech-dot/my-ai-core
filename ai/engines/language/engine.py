from ai.infrastructure.engine_interface import BaseEngine
from ai.infrastructure.anthropic_client import generate_response
from ai.engines.tools.engine import ANTHROPIC_TOOLS, execute_tool

class LanguageEngine(BaseEngine):
    name = "language"
    enabled_by_default = True

    def process(self, request, context=None):
        prompt = request.get("prompt", "") if isinstance(request, dict) else request
        result = generate_response(
            prompt,
            "You are a helpful assistant. Answer clearly and honestly. "
            "Do not claim to perform actions you cannot perform.",
            tools=ANTHROPIC_TOOLS,
            tool_executor=execute_tool,
        )
        return {
            "answer": result["text"],
            "engine": "anthropic-language",
            "tool_used": result["tool_used"],
        }
