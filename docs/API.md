# API protocol

Base URL:
`https://api.github.com/repos/{owner}/{repo}`

All requests use:
- `Authorization: Bearer GH_TOKEN`
- `Accept: application/vnd.github+json` for JSON endpoints
- `X-GitHub-Api-Version: 2022-11-28`

## Submit a job

`POST /actions/workflows/ai-worker.yml/dispatches`

```json
{
  "ref": "main",
  "inputs": {
    "job_id": "job_example123",
    "prompt": "calculate 12 + 30 + 8"
  }
}
```

The workflow is asynchronous. A successful dispatch means queued/accepted, not completed.

## Retrieve result

`GET /contents/data/jobs/{job_id}.json?ref=main`

Send:
`Accept: application/vnd.github.raw+json`

On success the response body is the raw JSON document:

```json
{
  "job_id": "job_example123",
  "status": "COMPLETED",
  "created_at": "2026-01-01T00:00:00+00:00",
  "completed_at": "2026-01-01T00:00:00+00:00",
  "answer": "50",
  "result": "50",
  "engine": "rule-based-v1"
}
```

Job IDs must contain 8-80 letters, numbers, underscores, or hyphens. `status` is `COMPLETED` or `FAILED`; `answer` and `result` contain the same response text for client compatibility.

A 404 means the result file is not present yet, or the workflow failed before committing it. Inspect Actions runs for failure details.

## Authentication permissions

Fine-grained PAT scoped to the private `my-ai-core` repository:
- Actions: Read and write (dispatch workflows)
- Contents: Read-only (read result JSON)
- Metadata: Read-only

The workflow's automatically provided `GITHUB_TOKEN` has Contents: write in the workflow YAML so it can commit result files.
