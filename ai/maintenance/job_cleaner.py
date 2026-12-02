#!/usr/bin/env python3
"""Safely clean old JSON job results from data/jobs/."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JOBS = ROOT / "data" / "jobs"
COMPLETED_DAYS = 7
FAILED_DAYS = 3
KEEP_NEWEST_COMPLETED = 100

COMPLETED = {"completed", "complete", "success", "succeeded", "done"}
FAILED = {"failed", "failure", "error", "cancelled", "canceled", "timed_out"}
ACTIVE = {"pending", "queued", "running", "processing", "in_progress",
          "in-progress", "started"}


def parse_time(value):
    try:
        if isinstance(value, (int, float)):
            return datetime.fromtimestamp(value, tz=timezone.utc)
        if isinstance(value, str) and value.strip():
            value = value.strip()
            if value.endswith("Z"):
                value = value[:-1] + "+00:00"
            result = datetime.fromisoformat(value)
            if result.tzinfo is None:
                result = result.replace(tzinfo=timezone.utc)
            return result.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError, OSError):
        pass
    return None


def read_job(path):
    try:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or not isinstance(data.get("status"), str):
            return None, None
        timestamp = None
        for key in ("completed_at", "finished_at", "updated_at",
                    "created_at", "timestamp"):
            timestamp = parse_time(data.get(key))
            if timestamp:
                break
        if timestamp is None:
            timestamp = datetime.fromtimestamp(path.stat().st_mtime,
                                                tz=timezone.utc)
        status = data["status"].strip().lower().replace(" ", "_")
        return status, timestamp
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None, None


def clean(dry_run=False):
    if not JOBS.is_dir():
        print(f"[job-cleaner] No jobs directory: {JOBS}")
        return

    now = datetime.now(timezone.utc)
    completed, failed = [], []
    kept = unknown = scanned = deleted = 0

    # Only direct-child JSON files are eligible; nested files are untouched.
    for path in sorted(JOBS.glob("*.json")):
        if path.is_symlink() or not path.is_file():
            kept += 1
            continue
        scanned += 1
        status, timestamp = read_job(path)
        if status in COMPLETED:
            completed.append((path, timestamp))
        elif status in FAILED:
            failed.append((path, timestamp))
        elif status in ACTIVE:
            kept += 1
            print(f"[KEEP active] {path.name}")
        else:
            kept += 1
            unknown += 1
            print(f"[KEEP unknown/invalid] {path.name}")

    completed.sort(key=lambda item: item[1], reverse=True)
    protected = {path for path, _ in completed[:KEEP_NEWEST_COMPLETED]}
    completed_cutoff = now.timestamp() - COMPLETED_DAYS * 86400
    failed_cutoff = now.timestamp() - FAILED_DAYS * 86400
    candidates = []

    for path, timestamp in completed:
        if path in protected or timestamp.timestamp() >= completed_cutoff:
            kept += 1
        else:
            candidates.append((path, "completed older than 7 days"))

    for path, timestamp in failed:
        if timestamp.timestamp() < failed_cutoff:
            candidates.append((path, "failed older than 3 days"))
        else:
            kept += 1

    for path, reason in candidates:
        if dry_run:
            print(f"[DRY RUN] Would delete {path.name}: {reason}")
            continue
        try:
            if path.parent == JOBS and path.suffix == ".json" and not path.is_symlink():
                path.unlink()
                deleted += 1
                print(f"[DELETED] {path.name}: {reason}")
            else:
                kept += 1
                print(f"[KEEP safety check failed] {path}")
        except OSError as exc:
            kept += 1
            print(f"[ERROR] Could not delete {path.name}: {exc}")

    if dry_run:
        deleted = len(candidates)
    print(f"[job-cleaner] scanned={scanned}, deleted={deleted}, "
          f"kept={kept}, unknown={unknown}, dry_run={dry_run}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true",
                        help="Preview deletions without deleting files.")
    clean(parser.parse_args().dry_run)
