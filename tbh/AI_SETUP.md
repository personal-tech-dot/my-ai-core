# Telegram AI chat setup

This repository supplies the AI instructions and TeleBotHost command logic. TeleBotHost runs the bot; GitHub Actions is not a continuously running bot server.

## Configure TeleBotHost environment variables

Set these in the bot host's secret/environment settings. Do not commit credentials to this repository.

- `OPENAI_API_KEY`: OpenAI API key with access to the Responses API
- `OPENAI_MODEL`: optional; defaults to `gpt-4.1-mini`
- `GITHUB_OWNER`: `personal-tech-dot`
- `GITHUB_REPO`: `my-ai-core`
- `GITHUB_REF`: optional; defaults to `main`
- `GITHUB_TOKEN`: fine-grained token with read-only Contents access to this repository

The OpenAI key is sent only to OpenAI. The GitHub token is used only to fetch `brain/system`. User messages and conversation history are not written to GitHub; the conversation history is stored per user in TeleBotHost's `db.user` storage.

## Add commands in TeleBotHost

Create these command entries and paste the corresponding file into each command's Logic field:

- `/ai` → `tbh/ai.tbl.js`
- `/ask` → alias to `/ai` (or use the same logic)
- `/reset` → `tbh/reset.tbl.js`
- `*` → wildcard fallback, using the code below

```javascript
const text = String(message || "").trim();
if (!text || text.startsWith("/")) return;
await Bot.runCommand("/ai", { prompt: text });
```

Keep direct command handlers ahead of the wildcard so commands such as `/compute` are not treated as chat prompts. Check that the wildcard receives the full message in `message` in your TeleBotHost configuration before enabling it.

## Smoke test

1. Send `/ai What can you do?` and confirm the bot replies.
2. Send another message to confirm per-user context is retained.
3. Send `/reset`, then ask what you said earlier; the bot should not have the prior conversation context.
4. If setup fails, verify the host environment variables, GitHub token's repository access, and OpenAI account/API access. Never paste secrets into chat or commit them to GitHub.
