
import ast
import operator

from ai.engines.intent.engine import IntentEngine
from ai.engines.language.engine import LanguageEngine
from ai.engines.reasoning.engine import ReasoningEngine
from ai.engines.response.engine import ResponseEngine
from ai.engines.tools.engine import ToolsCallerEngine
from ai.infrastructure.anthropic_client import AnthropicAPIError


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
        try:
            if intent["intent"] == "reasoning":
                engine_result = ReasoningEngine().process(prompt)
            else:
                engine_result = LanguageEngine().process(prompt)
            result = ResponseEngine().process(engine_result)
        except AnthropicAPIError as exc:
            message = f"AI provider error: {exc}"
            return {
                "answer": message,
                "response": message,
                "engine": "anthropic",
                "success": False,
                "error": str(exc),
                "intent": intent.get("intent"),
            }

    result["intent"] = intent.get("intent")
    result["response"] = result["answer"]
    return result
