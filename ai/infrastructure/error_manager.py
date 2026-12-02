"""Common guarded engine invocation."""
def safe_engine_call(manager, name, request, context=None):
    try:
        return manager.run(name, request, context)
    except Exception as exc:
        return {"success": False, "error": str(exc)}
