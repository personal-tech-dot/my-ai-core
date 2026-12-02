# Telegram AI chat setup

This repository supplies TeleBotHost command logic and AI routing instructions. TeleBotHost runs the bot and manages the selected AI provider.

## Configure TeleBotHost

Configure the AI provider, model, and provider credentials in TeleBotHost itself. Do not commit credentials or private keys to this repository.

GitHub is optional and is used only for private configuration and knowledge retrieval:

- `GITHUB_OWNER`: `personal-tech-dot`
- `GITHUB_REPO`: `my-ai-core`
- `GITHUB_REF`: optional; defaults to `main`
- `GITHUB_TOKEN`: fine-grained token with read-only Contents access

Conversation data and per-user history are stored in TeleBotHost's `db.user` storage. They are not written to GitHub.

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
4. If setup fails, verify the provider settings and credentials configured in TeleBotHost. Never paste secrets into chat or commit them to GitHub.
