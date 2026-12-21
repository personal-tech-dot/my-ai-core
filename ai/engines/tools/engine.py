"""Tool caller with an explicit allow-list registry."""
import ast
import math
import operator
import re
from datetime import date, datetime, timedelta, timezone

from ai.infrastructure.engine_interface import BaseEngine

_MYANMAR_DIGITS = str.maketrans("၀၁၂၃၄၅၆၇၈၉", "0123456789")

_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}

def _calculate(expression):
    if not expression or len(expression) > 160:
        raise ValueError("Invalid expression length.")
    tree = ast.parse(expression, mode="eval")
    if sum(1 for _ in ast.walk(tree)) > 60:
        raise ValueError("Expression is too complex.")
    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPS:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 8:
                raise ValueError("Exponent is too large.")
            value = _OPS[type(node.op)](left, right)
            if not isinstance(value, (int, float)) or not math.isfinite(value) or abs(value) > 10**15:
                raise ValueError("Invalid or oversized result.")
            return value
        if isinstance(node, ast.UnaryOp) and type(node.op) in _OPS:
            return _OPS[type(node.op)](visit(node.operand))
        raise ValueError("Unsupported arithmetic expression.")
    return visit(tree)

def calculator(args):
    return {"result": str(_calculate(str(args.get("expression", ""))))}

def text_stats(args):
    text = str(args.get("text", "")).strip()
    if not text:
        raise ValueError("No text provided.")
    return {"characters": len(text), "words": len(re.findall(r"\S+", text)),
            "lines": len(text.splitlines()) or 1}


def _format_number(value):
    if not math.isfinite(value) or abs(value) > 10**15:
        raise ValueError("Result is invalid or too large.")
    rendered = f"{value:.6f}".rstrip("0").rstrip(".")
    return "0" if rendered in {"-0", ""} else rendered


def percentage(args):
    percent = float(args.get("percent", 0))
    value = float(args.get("value", 0))
    return {"result": _format_number(value * percent / 100)}


_UNIT_ALIASES = {
    "mm": ("length", 0.001), "millimeter": ("length", 0.001),
    "millimeters": ("length", 0.001), "cm": ("length", 0.01),
    "centimeter": ("length", 0.01), "centimeters": ("length", 0.01),
    "m": ("length", 1), "meter": ("length", 1), "meters": ("length", 1),
    "km": ("length", 1000), "kilometer": ("length", 1000),
    "kilometers": ("length", 1000), "in": ("length", 0.0254),
    "inch": ("length", 0.0254), "inches": ("length", 0.0254),
    "ft": ("length", 0.3048), "foot": ("length", 0.3048),
    "feet": ("length", 0.3048), "yd": ("length", 0.9144),
    "yard": ("length", 0.9144), "yards": ("length", 0.9144),
    "mi": ("length", 1609.344), "mile": ("length", 1609.344),
    "miles": ("length", 1609.344),
    "mg": ("mass", 0.001), "milligram": ("mass", 0.001),
    "milligrams": ("mass", 0.001), "g": ("mass", 1),
    "gram": ("mass", 1), "grams": ("mass", 1),
    "kg": ("mass", 1000), "kilogram": ("mass", 1000),
    "kilograms": ("mass", 1000), "oz": ("mass", 28.349523125),
    "ounce": ("mass", 28.349523125), "ounces": ("mass", 28.349523125),
    "lb": ("mass", 453.59237), "lbs": ("mass", 453.59237),
    "pound": ("mass", 453.59237), "pounds": ("mass", 453.59237),
}
_TEMPERATURE_UNITS = {
    "c": "c", "°c": "c", "celsius": "c",
    "f": "f", "°f": "f", "fahrenheit": "f",
    "k": "k", "kelvin": "k",
}
_TEMPERATURE_SYMBOLS = {"c": "°C", "f": "°F", "k": "K"}


def unit_convert(args):
    value = float(args.get("value"))
    source = str(args.get("from_unit", "")).strip().lower()
    target = str(args.get("to_unit", "")).strip().lower()
    if not math.isfinite(value) or abs(value) > 10**15:
        raise ValueError("Value is invalid or too large.")

    if source in _TEMPERATURE_UNITS and target in _TEMPERATURE_UNITS:
        source, target = _TEMPERATURE_UNITS[source], _TEMPERATURE_UNITS[target]
        display_target = _TEMPERATURE_SYMBOLS[target]
        celsius = value if source == "c" else (
            (value - 32) * 5 / 9 if source == "f" else value - 273.15
        )
        if celsius < -273.15:
            raise ValueError("Temperature cannot be below absolute zero.")
        converted = celsius if target == "c" else (
            celsius * 9 / 5 + 32 if target == "f" else celsius + 273.15
        )
    else:
        source_unit = _UNIT_ALIASES.get(source)
        target_unit = _UNIT_ALIASES.get(target)
        if not source_unit or not target_unit or source_unit[0] != target_unit[0]:
            raise ValueError("Those units are not supported for conversion.")
        converted = value * source_unit[1] / target_unit[1]
        display_target = target

    return {"result": f"{_format_number(converted)} {display_target}"}


def date_calculation(args):
    operation = args.get("operation")
    if operation == "today":
        today = datetime.now(timezone.utc).date()
        return {"result": today.isoformat(), "timezone": "UTC"}
    if operation == "time":
        now = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return {"result": now, "timezone": "UTC"}
    if operation == "add_days":
        value = date.fromisoformat(str(args.get("date", "")))
        return {"result": (value + timedelta(days=int(args.get("days", 0)))).isoformat()}
    if operation == "days_between":
        first = date.fromisoformat(str(args.get("start", "")))
        second = date.fromisoformat(str(args.get("end", "")))
        return {"result": str(abs((second - first).days))}
    raise ValueError("Unsupported date operation.")


def text_find(args):
    text = str(args.get("text", ""))
    term = str(args.get("term", ""))
    if not term:
        raise ValueError("Search text cannot be empty.")
    count = len(re.findall(re.escape(term), text, flags=re.IGNORECASE))
    return {"found": count > 0, "matches": count}


def text_transform(args):
    text = str(args.get("text", ""))
    operation = args.get("operation")
    if operation == "uppercase":
        return {"result": text.upper()}
    if operation == "lowercase":
        return {"result": text.lower()}
    raise ValueError("Unsupported text operation.")


def list_tools(args):
    return {"available_tools": list(TOOL_REGISTRY)}

TOOL_REGISTRY = {
    "calculator": calculator,
    "text_stats": text_stats,
    "percentage": percentage,
    "unit_convert": unit_convert,
    "date": date_calculation,
    "text_find": text_find,
    "text_transform": text_transform,
    "help": list_tools,
}

class ToolsCallerEngine(BaseEngine):
    name = "tools_caller"
    enabled_by_default = True

    def process(self, request, context=None):
        raw = str(request).strip()
        low = raw.lower()
        if low in {"hi", "hello", "hey", "မင်္ဂလာပါ", "ဟယ်လို"}:
            return {"handled": True, "answer": "Hello! I am my-ai-core. Tools Caller is ready.",
                    "tool_used": None}
        if low in {"help", "/help", "tools", "list tools", "what tools can you use",
                   "အကူအညီ", "ဘာလုပ်နိုင်လဲ", "ကိရိယာများ"}:
            result = TOOL_REGISTRY["help"]({})
            return {"handled": True, "answer": "Available tools: " + ", ".join(result["available_tools"]),
                    "tool_used": "help"}

        stats_match = re.match(
            r"^(?:count words|word count|text stats)\s*:\s*(.*)$",
            raw,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if stats_match is None:
            stats_match = re.match(
                r"^(?:how many words(?: are)? in|count words in|စကားလုံးရေတွက်|"
                r"စကားလုံးဘယ်နှလုံး)\s*[:：]?\s*(.+)$",
                raw,
                flags=re.IGNORECASE | re.DOTALL,
            )
        if stats_match:
            try:
                result = text_stats({"text": stats_match.group(1)})
            except ValueError:
                return {
                    "handled": True,
                    "answer": "Please include the text you want counted.",
                    "tool_used": "text_stats",
                }
            return {"handled": True, "answer": (
                f"Text statistics:\nCharacters: {result['characters']}\n"
                f"Words: {result['words']}\nLines: {result['lines']}"),
                "tool_used": "text_stats"}

        translated = raw.translate(_MYANMAR_DIGITS)
        percent_match = re.search(
            r"(-?\d+(?:\.\d+)?)\s*(?:%|percent(?:age)?)\s*"
            r"(?:of|အနက်)\s*(-?\d+(?:\.\d+)?)",
            translated,
            flags=re.IGNORECASE,
        )
        if percent_match is None:
            percent_match = re.search(
                r"(-?\d+(?:\.\d+)?)\s*(?:ရာခိုင်နှုန်း|%|percent(?:age)?)\s*"
                r"(?:၏|အနက်|of)\s*(-?\d+(?:\.\d+)?)",
                translated,
                flags=re.IGNORECASE,
            )
        if percent_match is None:
            burmese_percent_match = re.search(
                r"(-?\d+(?:\.\d+)?)\s*(?:၏|ရဲ့)\s*"
                r"(-?\d+(?:\.\d+)?)\s*ရာခိုင်နှုန်း",
                translated,
            )
            if burmese_percent_match:
                percent_match = burmese_percent_match
                percentage_value_first = True
            else:
                percentage_value_first = False
        else:
            percentage_value_first = False
        if percent_match:
            percent, value = (
                (percent_match.group(2), percent_match.group(1))
                if percentage_value_first
                else (percent_match.group(1), percent_match.group(2))
            )
            try:
                result = percentage({
                    "percent": percent,
                    "value": value,
                })
                return {"handled": True, "answer": result["result"], "tool_used": "percentage"}
            except (TypeError, ValueError, OverflowError):
                return {"handled": True, "answer": "Please provide a valid percentage and value.",
                        "tool_used": "percentage"}

        unit_match = re.fullmatch(
            r"\s*(?:convert\s+|ပြောင်း(?:ပေး)?\s*)?"
            r"(-?\d+(?:\.\d+)?)\s*([a-zA-Z°]+)\s+(?:to|into|in|သို့)\s*"
            r"([a-zA-Z°]+)[.!?။]?\s*",
            translated,
            flags=re.IGNORECASE,
        )
        if unit_match:
            try:
                result = unit_convert({
                    "value": unit_match.group(1),
                    "from_unit": unit_match.group(2),
                    "to_unit": unit_match.group(3),
                })
                return {"handled": True, "answer": result["result"], "tool_used": "unit_convert"}
            except (TypeError, ValueError) as exc:
                return {"handled": True, "answer": str(exc), "tool_used": "unit_convert"}

        if low in {"today", "date", "what date is it", "ဒီနေ့ရက်စွဲ", "ဒီနေ့ ဘယ်နေ့လဲ"}:
            result = date_calculation({"operation": "today"})
            return {
                "handled": True,
                "answer": f"Today (UTC) is {result['result']}.",
                "tool_used": "date",
            }

        if low in {"time", "what time is it", "current time", "အချိန်ဘယ်လောက်လဲ"}:
            result = date_calculation({"operation": "time"})
            return {
                "handled": True,
                "answer": f"Current UTC time is {result['result']}.",
                "tool_used": "date",
            }

        date_match = re.fullmatch(
            r"(?:days between|ရက်ကွာခြားချက်)\s+(\d{4}-\d{2}-\d{2})"
            r"\s+(?:and|နဲ့)\s+(\d{4}-\d{2}-\d{2})[?။]?",
            translated,
            flags=re.IGNORECASE,
        )
        if date_match:
            try:
                result = date_calculation({
                    "operation": "days_between",
                    "start": date_match.group(1),
                    "end": date_match.group(2),
                })
                return {"handled": True, "answer": result["result"] + " days", "tool_used": "date"}
            except ValueError:
                return {"handled": True, "answer": "Please use valid dates in YYYY-MM-DD format.",
                        "tool_used": "date"}

        date_match = re.fullmatch(
            r"(?:add\s+)?(-?\d+)\s+days?\s+(?:to|after)\s+(\d{4}-\d{2}-\d{2})[?။]?",
            translated,
            flags=re.IGNORECASE,
        )
        if date_match:
            try:
                result = date_calculation({
                    "operation": "add_days",
                    "days": date_match.group(1),
                    "date": date_match.group(2),
                })
                return {"handled": True, "answer": result["result"], "tool_used": "date"}
            except ValueError:
                return {"handled": True, "answer": "Please use a valid date in YYYY-MM-DD format.",
                        "tool_used": "date"}

        find_match = re.fullmatch(
            r'find\s+"([^"]+)"\s+in\s+"(.*)"',
            raw,
            flags=re.IGNORECASE | re.DOTALL,
        )
        if find_match:
            result = text_find({"term": find_match.group(1), "text": find_match.group(2)})
            return {
                "handled": True,
                "answer": (
                    f"Found {result['matches']} match(es)."
                    if result["found"]
                    else "Not found."
                ),
                "tool_used": "text_find",
            }

        transform_match = re.match(r"^(uppercase|lowercase)\s*:\s*(.*)$", raw, flags=re.IGNORECASE | re.DOTALL)
        if transform_match:
            operation = transform_match.group(1).lower()
            result = text_transform({"operation": operation, "text": transform_match.group(2)})
            return {"handled": True, "answer": result["result"], "tool_used": "text_transform"}

        candidate = raw
        for prefix in ("calculate ", "calc ", "compute ", "what is "):
            if low.startswith(prefix):
                candidate = raw[len(prefix):].strip()
                break
        if candidate.startswith(("တွက် ", "တွက်ပေး", "တွက်ချက်")):
            candidate = re.sub(r"^(?:တွက်(?:ပေး)?|တွက်ချက်)(?:ပါ)?\s*", "", candidate)
        candidate = candidate.translate(_MYANMAR_DIGITS)
        candidate = re.sub(r"\bmultiplied by\b|\btimes\b", "*", candidate, flags=re.IGNORECASE)
        candidate = re.sub(r"\bdivided by\b", "/", candidate, flags=re.IGNORECASE)
        candidate = re.sub(r"\bplus\b", "+", candidate, flags=re.IGNORECASE)
        candidate = re.sub(r"\bminus\b", "-", candidate, flags=re.IGNORECASE)
        candidate = candidate.replace("မြှောက်", "*").replace("ပေါင်း", "+")
        candidate = candidate.replace("နုတ်", "-").replace("စား", "/")
        candidate = re.sub(r"\s*(?:တွက်ပေးပါ?|တွက်ချက်ပါ?)\s*$", "", candidate)
        candidate = candidate.rstrip(" ?")
        candidate = candidate.replace("×", "*").replace("÷", "/")
        if re.fullmatch(r"[0-9\s.+\-*/()%]+", candidate):
            try:
                result = calculator({"expression": candidate})
                return {"handled": True, "answer": result["result"], "tool_used": "calculator"}
            except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
                return {
                    "handled": True,
                    "answer": "I couldn't calculate that expression. Please check the arithmetic.",
                    "tool_used": "calculator",
                }

        return {"handled": False}
