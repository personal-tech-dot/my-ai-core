from ai.infrastructure.engine_interface import BaseEngine

class LanguageEngine(BaseEngine):
    name = "language"
    enabled_by_default = True

    def process(self, request, context=None):
        return {
            "answer": (
                "I’m running offline and can’t answer open-ended questions. "
                "I can greet you, list tools, calculate arithmetic, and count "
                "text. Try “help”, “calculate 25 times 4”, or "
                "“count words: Hello world”."
            ),
            "engine": "offline-language",
        }
