"""Shared interface for every engine."""
class BaseEngine:
    name = "base"
    version = "1.0"
    enabled_by_default = False

    def initialize(self, config=None):
        self.config = config or {}
        self.initialized = True
        return True

    def process(self, request, context=None):
        raise NotImplementedError

    def get_status(self):
        return {
            "name": self.name,
            "version": self.version,
            "initialized": getattr(self, "initialized", False),
            "enabled": getattr(self, "enabled", self.enabled_by_default),
        }
