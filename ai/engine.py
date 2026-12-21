
import ast
import operator

from ai.engines.intent.engine import IntentEngine
from ai.engines.response.engine import ResponseEngine
from ai.engines.tools.engine import ToolsCallerEngine


def safe_math(expression):
    operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
    }

    try:
        tree = ast.parse(expression, mode="eval")

        def calculate(node):
            if isinstance(node, ast.Expression):
                return calculate(node.body)

            if isinstance(node, ast.Constant):
                if isinstance(node.value, (int, float)):
                    return node.value

            if isinstance(node, ast.BinOp):
                op = operators.get(type(node.op))
                if op is None:
                    raise ValueError("Unsupported operator")

                left = calculate(node.left)
                right = calculate(node.right)

                if isinstance(node.op, ast.Pow) and abs(right) > 10:
                    raise ValueError("Exponent too large")

                return op(left, right)

            if isinstance(node, ast.UnaryOp):
                if isinstance(node.op, ast.USub):
                    return -calculate(node.operand)
                if isinstance(node.op, ast.UAdd):
                    return calculate(node.operand)

            raise ValueError("Invalid expression")

        result = calculate(tree)
        return str(result)

    except Exception:
        return None


def answer(prompt):
    prompt = str(prompt or "").strip()

    if not prompt:
        return {
            "answer": "Please enter a message.",
            "response": "Please enter a message.",
            "engine": "my-ai-core-modular-v1",
        }

    if len(prompt) > 4000:
        return {
            "answer": "Your request is too long. Maximum is 4,000 characters.",
            "response": "Your request is too long. Maximum is 4,000 characters.",
            "engine": "my-ai-core-modular-v1",
        }

    intent = IntentEngine().process(prompt)
    handled = ToolsCallerEngine().process(prompt)

    if handled.get("handled"):
        result = ResponseEngine().process(handled)
    else:
        text = prompt.lower()
        if text in ("help", "/help", "what can you do?", "what can you do",
                    "tools", "list tools", "what tools can you use"):
            available = "calculator, text_stats, help"
            result = ResponseEngine().process(
                {"answer": "Available tools: " + available, "tool_used": "help"}
            )
        else:
            result = ResponseEngine().process(
                "I received your message, but this initial engine does not yet "
                "have a trained language model. I can currently handle greetings, "
                "help, and basic arithmetic."
            )

    result["intent"] = intent.get("intent")
    result["response"] = result["answer"]
    return result
