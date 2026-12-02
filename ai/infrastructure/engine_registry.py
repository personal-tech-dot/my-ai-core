"""Engine registration and lookup."""
class EngineRegistry:
    def __init__(self):
        self._engines = {}

    def register(self, engine):
        if not getattr(engine, "name", None):
            raise ValueError("Engine must define a name.")
        if engine.name in self._engines:
            raise ValueError("Duplicate engine: " + engine.name)
        self._engines[engine.name] = engine

    def get(self, name):
        return self._engines.get(name)

    def list(self):
        return [engine.get_status() for engine in self._engines.values()]
