"""GitHub Actions entry point. Writes a result JSON file for the TBH client."""
import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from ai.engine import answer

job_id = os.environ.get("AI_JOB_ID", "").strip()
prompt = os.environ.get("AI_PROMPT", "")

if not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", job_id):
    raise SystemExit("Invalid job ID.")
if len(prompt) > 4000:
    raise SystemExit("Prompt exceeds 4,000 characters.")

result = {
    "job_id": job_id,
    "status": "completed",
    "created_at": datetime.now(timezone.utc).isoformat(),
    **answer(prompt),
}

target = Path("data/jobs") / f"{job_id}.json"
target.parent.mkdir(parents=True, exist_ok=True)
target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(f"Completed job {job_id} using {result['engine']}")
