# my-ai-core — GitHub Actions Offline Assistant

A no-external-AI-API starter architecture:
- TeleBotHost submits jobs through the GitHub REST API.
- GitHub Actions runs a deterministic, rule-based Python worker.
- The worker commits one JSON result per job under `data/jobs/`.
- TeleBotHost retrieves results through the GitHub Contents API.

The offline tools handle greetings, help, safe arithmetic, percentages, unit conversions, date calculations, text operations, and lookups in the local knowledge files. Open-ended language and reasoning responses require a model and are not available in this no-key setup.

## Offline tools

Examples:
- `calculate 25 times 4` or `တွက် ၂၅ မြှောက် ၄`
- `what is 15% of 200`
- `convert 5 km to mi`
- `what time is it`
- `days between 2026-01-01 and 2026-01-04`
- `count words: Hello world` or `စကားလုံးရေတွက်: မင်္ဂလာပါ မိတ်ဆွေ`
- `find "world" in "Hello world"` or `uppercase: hello world`

Questions that match entries in `knowledge/*.json` return the corresponding local note. Date and time answers use UTC. The rules and knowledge files can be extended without adding an API key or external package.

## Repository layout

```text
my-ai-core/
├── .github/workflows/ai-worker.yml
├── ai/
│   ├── __init__.py
│   ├── engine.py
│   └── worker.py
├── data/jobs/.gitkeep
├── tbh/
│   ├── 01-ai.tbl
│   ├── 02-airesult.tbl
│   ├── 03-aistatus.tbl
│   └── 04-ghstatus.tbl
├── docs/API.md
└── README.md
```

## 1. Upload to your private repository

Upload the contents of this ZIP into the root of your existing private repository:
`my-ai-core`, branch `main`.

Keep `.github/workflows/ai-worker.yml` at exactly that path.

## 2. GitHub Actions settings

In repository Settings → Actions → General:
- Allow GitHub Actions.
- Workflow permissions: Read and write permissions.

The workflow also declares `contents: write` explicitly.

## 3. Configure TBH environment variables

In TeleBotHost → your bot → ENV / Secrets, configure:

| Name | Value |
|---|---|
| `GH_TOKEN` | Fine-grained GitHub PAT |
| `GITHUB_OWNER` | Your GitHub username or organization |
| `GITHUB_REPO` | `my-ai-core` |
| `GITHUB_REF` | `main` |

For `GH_TOKEN`, grant access to this private repository and:
- Actions: Read and write
- Contents: Read-only
- Metadata: Read-only (normally automatic)

The workflow itself uses GitHub's built-in `GITHUB_TOKEN` with Contents write permission to commit result files. Never put the PAT in the repository or workflow.

## 4. Add TBH commands

Create four commands in the TeleBotHost dashboard. Copy the matching `.tbl` file contents into each command's Logic field. The command names are:
- `/ai`
- `/airesult`
- `/aistatus`
- `/ghstatus`

No static Answer is required. The TBL code sends the response itself.

## 5. Test

1. Send `/ghstatus`.
2. Send `/ai hello`.
3. Copy the returned job ID.
4. Send `/airesult JOB_ID` after the workflow has had time to finish.

Expected starter response for `/ai hello`:
`Hello! I am my-ai-core, running with the local rule-based engine.`

Expected arithmetic test:
`/ai calculate 12 + 30 + 8`

Expected answer: `50`

## Web dashboard

The repository includes a Vercel-ready dashboard at `public/index.html` with:

- local data search
- assistant chat using `ai.engine.answer()`
- direct engine runner
- calculator, text, percentage, and transform tools
- local job history
- optional GitHub Actions job dispatch

### Deploy to Vercel

1. Import the GitHub repository in Vercel.
2. Leave the framework preset and build command as-is.
3. Add these environment variables for job dispatch:

| Name | Value |
|---|---|
| `GITHUB_TOKEN` | Fine-grained PAT with Actions: read and write |
| `GITHUB_OWNER` | Repository owner |
| `GITHUB_REPO` | Repository name |
| `GITHUB_BRANCH` | `main` |
| `TELEGRAM_BOT_TOKEN` | Bot token used only for signed Web App sessions and message delivery |
| `TELEGRAM_DELIVERY_ENABLED` | `false` by default; set to `true` only after Telegram setup is ready |

The data search, assistant, engine runner, and tools work without GitHub credentials.
Job dispatch is disabled until the GitHub variables are configured. Telegram delivery
requires the Telegram bot token, and users must open the dashboard from the bot's
Telegram Web App button. The bot must be able to access each source message and users
must have started a private chat with the bot. Delivery is intentionally disabled by
default; keep `TELEGRAM_DELIVERY_ENABLED` unset or `false` until real source message IDs
are populated and Telegram Web App access is configured.
The dashboard dispatches only user-requested jobs; it does not include schedule runners.

The index stores searchable metadata and `telegram_chat_id` /
`telegram_message_id` references, not the original Telegram content. Populate those
IDs from the source messages before an item can be selected for delivery. The included
sample items intentionally have null Telegram references.
The live split index format is stored under `index/` and `tags/`; `config/schema.json`
mirrors the reference schema in `schemas/telegram-reference-index.schema.json`.
`data/index_data.json` remains a compatibility mirror. The API validates IDs, aliases,
item fields, and matching chat/message references when loading the split layout.

### Scheduled Telegram auto-indexer

The `08 Telegram Auto Indexer` GitHub Actions workflow polls every five minutes and
indexes new channel posts from an allowlist. It requires a **separate Telegram bot**
from the TeleBotHost bot, because `getUpdates` polling cannot run while a bot has a
webhook. Add the indexer bot as a channel administrator with access to channel posts,
then add the repository Actions secret `TELEGRAM_INDEXER_BOT_TOKEN`.

To find a channel's numeric chat ID, first make sure the indexer bot is an admin and a
new post has arrived. Run the workflow manually with `discover_only` enabled; it prints
pending channel IDs without consuming updates or changing index files. Add each
approved source to `config/telegram-indexer.json`, for example:

```json
{
  "version": "1.0",
  "type": "telegram_indexer_config",
  "sources": [
    {
      "chat_id": "-1001234567890",
      "category": "Technology",
      "tags": ["AI", "Technology"],
      "enabled": true,
      "access_granted": true
    }
  ]
}
```

Commit the allowlist. Subsequent scheduled runs store searchable metadata and the
source `telegram_chat_id` / `telegram_message_id` in `data/index_data.json`, and commit
the polling offset in `data/telegram_indexer_state.json`. It indexes posts received
after the bot is an administrator; Telegram's Bot API does not provide historical
channel-message backfill. With an empty allowlist or missing secret, the workflow safely
skips indexing.

## Important async behavior

GitHub Actions is not a permanent web server. `/ai` only dispatches a workflow and returns a job ID. `/airesult` checks the committed result file. If it is not ready yet, wait and check again.

A workflow failure may leave no result file. Inspect the Actions tab in GitHub for its run logs.

## Security and limits

- Do not expose `GH_TOKEN`.
- Restrict who can use `/ai` if your bot is public.
- The worker does not execute arbitrary code or browse the internet.
- Open-ended language and reasoning require an external model and are unavailable without one.
- GitHub Actions has usage quotas, execution limits, and queue delays.
- Result files are committed to the repository. Consider periodic cleanup once the system grows.
