
import os
import sys
import json
import re
from datetime import datetime, timezone

# Add repository root to Python path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from ai.engine import answer


def validate_job_id(job_id):
    if not isinstance(job_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,80}", job_id):
        raise ValueError("AI_JOB_ID must contain 8-80 letters, numbers, underscores, or hyphens.")


def build_output(job_id, result):
    completed_at = datetime.now(timezone.utc).isoformat()
    answer_text = str(result.get("answer", result.get("result", "")))
    output = {
        **result,
        "job_id": job_id,
        "status": "COMPLETED" if result.get("success", True) else "FAILED",
        "created_at": completed_at,
        "completed_at": completed_at,
        "answer": answer_text,
        "result": answer_text,
    }
    return output


def main():
    job_id = os.environ.get("AI_JOB_ID", "manual_test")
    validate_job_id(job_id)
    prompt = os.environ.get("AI_PROMPT", "") or "Hello, test AI worker"
    output = build_output(job_id, answer(prompt))

    os.makedirs("data/jobs", exist_ok=True)
    with open(f"data/jobs/{job_id}.json", "w", encoding="utf-8") as file:
        json.dump(output, file, ensure_ascii=False, indent=2)

    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
