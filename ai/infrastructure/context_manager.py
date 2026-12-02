"""Builds a small request context shared by engines."""
def build_context(prompt):
    return {
        "prompt": prompt,
        "language_hint": "my",
        "source": "telegram",
    }
