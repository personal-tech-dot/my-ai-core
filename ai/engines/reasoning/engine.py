from ai.infrastructure.engine_interface import BaseEngine
from ai.engines.knowledge.engine import KnowledgeEngine

class ReasoningEngine(BaseEngine):
    name = "reasoning"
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
                "ဒေသတွင်းအသိပညာဖိုင်များတွင် သက်ဆိုင်သောအချက်အလက်ကို မတွေ့ပါ။ "
                "ပိုမိုကျယ်ပြန့်သော အကြောင်းပြချက်ပေးခြင်းအတွက် AI model လိုအပ်ပါသည်။"
            )
        else:
            message = (
                "I couldn’t find a matching note in the local knowledge base. "
                "Open-ended reasoning needs an AI model, which is not available "
                "in this offline setup."
            )
        return {
            "answer": message,
            "engine": "offline-reasoning",
        }
