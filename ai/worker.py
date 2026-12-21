
import os
import sys
import json
from datetime import datetime, timezone

# Add repository root to Python path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ai.engine import answer

job_id = os.environ.get("AI_JOB_ID", "manual_test")
prompt = os.environ.get("AI_PROMPT", "")

if not prompt:
    prompt = "Hello, test AI worker"

result = answer(prompt)

output = {
    "job_id": job_id,
    "status": "completed" if result.get("success", True) else "failed",
    "created_at": datetime.now(timezone.utc).isoformat(),
    **result
}

os.makedirs("data/jobs", exist_ok=True)

with open(f"data/jobs/{job_id}.json", "w", encoding="utf-8") as file:
    json.dump(output, file, ensure_ascii=False, indent=2)

print(json.dumps(output, ensure_ascii=False, indent=2))
