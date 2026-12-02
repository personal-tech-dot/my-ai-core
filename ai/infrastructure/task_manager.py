"""Simple task envelope; asynchronous scheduling can be added later."""
import time
import uuid

def create_task(engine, payload):
    return {
        "task_id": "task_" + str(int(time.time())) + "_" + uuid.uuid4().hex[:8],
        "engine": engine,
        "payload": payload,
        "status": "queued",
    }
