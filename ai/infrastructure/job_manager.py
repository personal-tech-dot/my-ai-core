"""Job metadata helpers."""
def job_result(job_id, result):
    return {"job_id": job_id, "status": "completed", **result}
