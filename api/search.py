import json
import os
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, urlparse


ROOT = Path(__file__).resolve().parent.parent


class handler(BaseHTTPRequestHandler):
    def _json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        query = parse_qs(urlparse(self.path).query).get("q", [""])[0].strip().lower()
        limit = 30

        try:
            index_path = ROOT / "data" / "index_data.json"
            index = json.loads(index_path.read_text(encoding="utf-8"))
        except Exception as exc:
            self._json(500, {"error": str(exc)})
            return

        items = index.get("items", [])
        aliases = index.get("aliases", {})

        if query:
            alias_target = aliases.get(query)
            matches = []
            for item in items:
                haystack = " ".join([
                    str(item.get("item_id", "")),
                    str(item.get("title", "")),
                    str(item.get("description", "")),
                    str(item.get("category", "")),
                    str(item.get("file_name", "")),
                    " ".join(item.get("tags", [])),
                ]).lower()
                if (alias_target and item.get("item_id") == alias_target) or query in haystack:
                    matches.append(item)
        else:
            matches = list(items)

        summaries = [{
            "item_id": item.get("item_id"),
            "title": item.get("title"),
            "description": item.get("description"),
            "category": item.get("category"),
            "file_name": item.get("file_name"),
            "file_type": item.get("file_type"),
            "tags": item.get("tags", []),
            "access_granted": item.get("access_granted", False),
            "status": item.get("status"),
            "has_telegram_source": (
                item.get("telegram_chat_id") is not None
                and item.get("telegram_message_id") is not None
            ),
        } for item in matches[:limit]]

        aliases_preview = [
            {"term": term, "item_id": item_id}
            for term, item_id in aliases.items()
            if not query or query in term.lower()
        ]

        self._json(200, {
            "query": query,
            "count": len(matches),
            "items": summaries,
            "aliases": aliases_preview[:20],
            "index": {"version": index.get("version"), "type": index.get("type")},
        })
