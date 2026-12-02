
import ast
import operator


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
        return {"response": "Please enter a message."}

    if prompt.lower() in ("hi", "hello", "hey"):
        return {"response": "Hello! How can I help you?"}

    if prompt.lower() in ("help", "/help"):
        return {
            "response": (
                "I am my-ai-core. "
                "I can currently handle greetings and basic arithmetic."
            )
        }

    result = safe_math(prompt)

    if result is not None:
        return {"response": f"Result: {result}"}

    return {
        "response": (
            "Your request was received successfully, "
            "but the language and reasoning engines "
            "are not implemented yet."
        )
    }
