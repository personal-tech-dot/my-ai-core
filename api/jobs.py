import json
import os
import re
import secrets
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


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

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()

    def do_GET(self):
        jobs_dir = ROOT / "data" / "jobs"
        jobs = []
        if jobs_dir.exists():
            for path in sorted(jobs_dir.glob("*.json"), reverse=True):
                try:
                    jobs.append(json.loads(path.read_text(encoding="utf-8")))
                except json.JSONDecodeError:
                    continue
        self._json(200, {"count": len(jobs), "jobs": jobs[:50]})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length) or b"{}")
            prompt = str(payload.get("prompt", "")).strip()
            if not prompt:
                self._json(400, {"error": "Prompt is required."})
                return

            token = os.getenv("GITHUB_TOKEN")
            owner = os.getenv("GITHUB_OWNER")
            repo = os.getenv("GITHUB_REPO")
            branch = os.getenv("GITHUB_BRANCH", "main")
            if not token or not owner or not repo:
                self._json(503, {
                    "error": "GitHub Actions is not configured.",
                    "required": ["GITHUB_TOKEN", "GITHUB_OWNER", "GITHUB_REPO"],
                })
                return

            job_id = "web_" + secrets.token_hex(8)
            api_url = f"https://api.github.com/repos/{owner}/{repo}/actions/workflows/ai-worker.yml/dispatches"
            body = json.dumps({
                "ref": branch,
                "inputs": {"job_id": job_id, "prompt": prompt, "chat_id": "web"},
            }).encode("utf-8")
            request = Request(api_url, data=body, method="POST", headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "Content-Type": "application/json",
            })
            try:
                with urlopen(request, timeout=20) as response:
                    status = response.status
            except HTTPError as exc:
                detail = exc.read().decode("utf-8", "replace")
                self._json(exc.code, {"error": "GitHub dispatch failed.", "detail": detail})
                return

            self._json(202, {"job_id": job_id, "status": "QUEUED", "prompt": prompt})
        except json.JSONDecodeError:
            self._json(400, {"error": "Invalid JSON."})
        except Exception as exc:
            self._json(500, {"error": str(exc)})
