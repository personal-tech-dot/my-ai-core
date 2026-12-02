"""Small deterministic starter engine. No external AI API or dependencies."""
import ast
import operator
import re

_ALLOWED = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}

def _safe_math(expression: str):
    if len(expression) > 160:
        raise ValueError("Expression is too long.")
    tree = ast.parse(expression, mode="eval")

    def visit(node):
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 8:
                raise ValueError("Exponent is too large.")
            value = _ALLOWED[type(node.op)](left, right)
            if abs(value) > 10**15:
                raise ValueError("Result is too large.")
            return value
        if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED:
            return _ALLOWED[type(node.op)](visit(node.operand))
        raise ValueError("Only basic arithmetic is supported.")

    return visit(tree)

def answer(prompt: str) -> dict:
    raw = (prompt or "").strip()
    if not raw:
        return {"answer": "Please provide a question.", "engine": "rule-based-v1"}

    if len(raw) > 4000:
        return {"answer": "Your request is too long. Maximum is 4,000 characters.", "engine": "rule-based-v1"}

    text = raw.lower().strip()

    if text in {"hi", "hello", "hey", "မင်္ဂလာပါ", "ဟယ်လို"}:
        result = "Hello! I am my-ai-core, running with the local rule-based engine."
    elif text in {"help", "/help", "what can you do?", "what can you do"}:
        result = (
            "I am the first my-ai-core prototype. I can respond to basic greetings "
            "and calculate arithmetic expressions. My reasoning and language engines "
            "are still under development."
        )
    else:
        candidate = raw
        for prefix in ("calculate ", "calc ", "what is ", "compute "):
            if text.startswith(prefix):
                candidate = raw[len(prefix):].strip()
                break
        candidate = candidate.replace("×", "*").replace("÷", "/")
        if re.fullmatch(r"[0-9\s.+\-*/()%]+", candidate):
            try:
                value = _safe_math(candidate)
                result = str(value)
            except (ValueError, SyntaxError, ZeroDivisionError, OverflowError):
                result = "I couldn't calculate that expression. Please check the arithmetic."
        else:
            result = (
                "I received your message, but this initial engine does not yet have "
                "a trained language model. I can currently handle greetings, help, "
                "and basic arithmetic. More language and reasoning capabilities "
                "will be added to my-ai-core."
            )

    return {"answer": result, "engine": "rule-based-v1"}
