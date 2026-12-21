from ai.infrastructure.engine_interface import BaseEngine
class IntentEngine(BaseEngine):
    name = "intent"
    enabled_by_default = True
    def process(self, request, context=None):
        text = str(request).lower().strip()
        if text in {"hi", "hello", "hey", "မင်္ဂလာပါ", "ဟယ်လို"}:
            intent = "greeting"
        elif text in {"help", "/help", "tools", "list tools", "what tools can you use"}:
            intent = "help"
        elif text.startswith(("calculate ", "calc ", "compute ", "what is ")):
            intent = "calculator"
        elif re_match_math(text):
            intent = "calculator"
        elif text.startswith(("count words:", "word count:", "text stats:")):
            intent = "text_stats"
        elif text.startswith(("why ", "how ", "explain ", "compare ", "analyze ",
                              "analyse ", "reason ", "solve ")):
            intent = "reasoning"
        else:
            intent = "language"
        return {"intent": intent}

def re_match_math(text):
    import re
    return bool(re.fullmatch(r"[0-9\s.+\-*/()%×÷]+", text))
