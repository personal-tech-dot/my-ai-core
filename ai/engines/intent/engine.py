import re

from ai.infrastructure.engine_interface import BaseEngine


class IntentEngine(BaseEngine):
    name = "intent"
    enabled_by_default = True

    def process(self, request, context=None):
        text = str(request).lower().strip()
        normalized = text.translate(str.maketrans("၀၁၂၃၄၅၆၇၈၉", "0123456789"))
        if text in {"hi", "hello", "hey", "မင်္ဂလာပါ", "ဟယ်လို"}:
            intent = "greeting"
        elif text in {
            "help", "/help", "tools", "list tools", "what tools can you use",
            "အကူအညီ", "ဘာလုပ်နိုင်လဲ", "ကိရိယာများ",
        }:
            intent = "help"
        elif text.startswith((
            "calculate ", "calc ", "compute ", "တွက် ", "တွက်ပေး",
            "တွက်ချက်",
        )) or re_match_math(normalized):
            intent = "calculator"
        elif re.search(r"\d+(?:\.\d+)?\s*(?:%|percent(?:age)?|ရာခိုင်နှုန်း)", normalized):
            intent = "percentage"
        elif re.search(r"\d+(?:\.\d+)?\s*[a-z°]+\s+(?:to|into|in)\s*[a-z°]+", normalized):
            intent = "unit_convert"
        elif text in {
            "today", "date", "what date is it", "time", "what time is it",
            "current time", "ဒီနေ့", "ဒီနေ့ရက်စွဲ", "ဒီနေ့ ဘယ်နေ့လဲ",
            "အချိန်ဘယ်လောက်လဲ",
        } or text.startswith(("days between ", "add ", "ရက်ကွာခြားချက်")) \
                or re.match(r"\d+\s+days?\s+(?:to|after)\b", normalized):
            intent = "date"
        elif text.startswith((
            "count words:", "word count:", "text stats:", "how many words",
            "count words in", "စကားလုံးရေတွက်", "စကားလုံးဘယ်နှလုံး",
        )):
            intent = "text_stats"
        elif text.startswith('find "') and " in " in text:
            intent = "text_find"
        elif text.startswith(("uppercase:", "lowercase:")):
            intent = "text_transform"
        elif text.startswith(("why ", "how ", "explain ", "compare ", "analyze ",
                              "analyse ", "reason ", "solve ", "ဘာကြောင့်",
                              "ဘာလို့", "ဘယ်လို")):
            intent = "reasoning"
        else:
            intent = "language"
        return {"intent": intent}

def re_match_math(text):
    normalized = text.translate(str.maketrans("၀၁၂၃၄၅၆၇၈၉", "0123456789")).strip()
    for prefix in ("what is ", "calculate ", "calc ", "compute ", "တွက် ", "တွက်ပေး", "တွက်ချက်"):
        if normalized.startswith(prefix):
            normalized = normalized[len(prefix):].strip()
            break
    normalized = re.sub(r"\bmultiplied by\b|\btimes\b", "*", normalized)
    normalized = re.sub(r"\bdivided by\b", "/", normalized)
    normalized = re.sub(r"\bplus\b", "+", normalized)
    normalized = re.sub(r"\bminus\b", "-", normalized)
    normalized = normalized.replace("မြှောက်", "*").replace("ပေါင်း", "+")
    normalized = normalized.replace("နုတ်", "-").replace("စား", "/")
    normalized = re.sub(r"\s*(?:တွက်ပေးပါ?|တွက်ချက်ပါ?)\s*$", "", normalized)
    return bool(re.fullmatch(r"[0-9\s.+\-*/()%×÷?]+", normalized))
