from ai.infrastructure.engine_interface import BaseEngine

class NetworkEngine(BaseEngine):
    name = "network"
    enabled_by_default = False

    def process(self, request, context=None):
        return {"available": False, "message": "Network/search engine is not installed yet."}
