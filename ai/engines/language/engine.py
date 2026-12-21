from ai.infrastructure.engine_interface import BaseEngine
from ai.engines.knowledge.engine import KnowledgeEngine

class LanguageEngine(BaseEngine):
    name = "language"
    enabled_by_default = True

    def process(self, request, context=None):
        knowledge = KnowledgeEngine().process(request)
        if knowledge["found"]:
            return {
                "answer": knowledge["answer"],
                "engine": "offline-knowledge",
                "knowledge_source": knowledge["source"],
            }

        prompt = request.get("prompt", "") if isinstance(request, dict) else str(request)
        if any("\u1000" <= character <= "\u109f" for character in prompt):
            message = (
                "ဒီစနစ်သည် အင်တာနက် သို့မဟုတ် AI model မသုံးဘဲ အလုပ်လုပ်နေပါသည်။ "
                "နှုတ်ဆက်ခြင်း၊ ကိရိယာစာရင်း၊ တွက်ချက်ခြင်းနှင့် စာသားစာရင်းအင်းတို့ကို "
                "လုပ်နိုင်ပါသည်။ ပိုမိုသတ်မှတ်ထားသော မေးခွန်းကို စမ်းမေးပါ။"
            )
        else:
            message = (
                "I’m running offline and can’t answer open-ended questions. "
                "I can greet you, search my local notes, calculate arithmetic, "
                "convert units, work with dates, and process text. Try “help”."
            )
        return {
            "answer": message,
            "engine": "offline-language",
        }
