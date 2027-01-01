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

## Web dashboard APIs

- `GET /api/search?q=...` searches the local index and returns compact item summaries. Telegram source chat/message IDs are not exposed to the browser.
- `POST /api/chat` runs the existing automatic intent/tool/engine routing for a prompt.
- `GET /api/engines` lists engine status, version, input/output shape, and capabilities.
- `POST /api/engines` runs an enabled engine with `{ "engine": "tools_caller", "request": "calculate 2 + 2" }`.
- `GET /api/jobs` lists recent local job result files.
- `POST /api/jobs` dispatches a GitHub Actions job when the GitHub environment variables are configured.
- `GET /api/telegram_send` reports whether Telegram delivery is enabled.
- `POST /api/telegram_send` accepts Telegram Web App `init_data` plus selected `item_ids`, verifies the signed and recent Telegram session, and copies the indexed original messages to that user's private chat.

The index is a metadata-only Telegram reference index (`type: telegram_reference_index`).
Each item may have `telegram_chat_id` and `telegram_message_id`; the delivery endpoint
only sends IDs already present in the repository index and only for active, access-
granted items. Keep `TELEGRAM_BOT_TOKEN` in Vercel environment variables, never in the
repository. Configure the dashboard as a Telegram Web App button in the bot so Telegram
provides signed `initData`. Delivery is disabled unless `TELEGRAM_DELIVERY_ENABLED=true`
and `TELEGRAM_BOT_TOKEN` is configured. The canonical index schema is
`schemas/telegram-reference-index.schema.json`; both search and delivery validate the
live JSON against the same required fields and reference pairing.

The GitHub Actions workflow `08 Telegram Auto Indexer` polls a separate Telegram
indexer bot every five minutes. Set `TELEGRAM_INDEXER_BOT_TOKEN` as a repository
Actions secret, add the bot as an administrator to source channels, and allowlist their
negative numeric chat IDs in `config/telegram-indexer.json`. Run the workflow manually
with `discover_only` enabled to print pending channel IDs without consuming updates.
Scheduled runs index new posts and update `data/index_data.json` plus
`data/telegram_indexer_state.json`; they do not backfill channel history. This polling
bot must not be the TeleBotHost webhook bot.

## Authentication permissions

Fine-grained PAT scoped to the private `my-ai-core` repository:
- Actions: Read and write (dispatch workflows)
- Contents: Read-only (read result JSON)
- Metadata: Read-only

The workflow's automatically provided `GITHUB_TOKEN` has Contents: write in the workflow YAML so it can commit result files.
