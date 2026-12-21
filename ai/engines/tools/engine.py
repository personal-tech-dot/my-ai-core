"""Tool caller with an explicit allow-list registry."""
import ast
import operator
import re
import math
from ai.infrastructure.engine_interface import BaseEngine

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

def list_tools(args):
    return {"available_tools": ["calculator", "text_stats", "help"]}

TOOL_REGISTRY = {
    "calculator": calculator,
    "text_stats": text_stats,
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
        if low in {"help", "/help", "tools", "list tools", "what tools can you use"}:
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
                r"^(?:how many words(?: are)? in|count words in)\s*:?\s*(.+)$",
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

        candidate = raw
        for prefix in ("calculate ", "calc ", "compute ", "what is "):
            if low.startswith(prefix):
                candidate = raw[len(prefix):].strip()
                break
        candidate = re.sub(r"\bmultiplied by\b|\btimes\b", "*", candidate, flags=re.IGNORECASE)
        candidate = re.sub(r"\bdivided by\b", "/", candidate, flags=re.IGNORECASE)
        candidate = re.sub(r"\bplus\b", "+", candidate, flags=re.IGNORECASE)
        candidate = re.sub(r"\bminus\b", "-", candidate, flags=re.IGNORECASE)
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
