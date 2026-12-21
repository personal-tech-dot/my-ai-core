# Telegram assistant setup (no AI provider required)

This repository includes a deterministic, rule-based assistant for TeleBotHost. It does not require a generative AI provider or AI API key.

## Add commands in TeleBotHost

- `/ai` → paste `tbh/ai.tbl.js` into the Logic field
- `/ask` → alias to `/ai` (or use the same logic)
- `/read` → paste `tbh/read.tbl.js` into the Logic field
- `/reset` → paste `tbh/reset.tbl.js` into the Logic field
- `*` → normal-message fallback:

```javascript
const text = String(message || "").trim();
if (!text || text.startsWith("/")) return;
await Bot.runCommand("/ai", { prompt: text });
```

Keep named commands ahead of the wildcard so `/read`, `/compute`, and other commands are not swallowed.

## What the no-provider assistant can do

- Respond to a few greetings and explain its supported features.
- Calculate one basic arithmetic operation (`+`, `-`, `*`, `/`), without `eval` or executing user code.
- Search English Wikipedia and return up to three relevant sentences selected from the article text, with a source link. This is an extractive summary, not generated prose.
- Read a public webpage using `/read https://example.com/` (uses the external Jina Reader service; see the reader command comments).

It cannot provide general language-model conversation, reliably interpret complex instructions, or search the entire web. Wikipedia lookup requires an internet connection to `en.wikipedia.org`; webpage reading sends the URL to Jina Reader. If you want richer open-ended answers later, configure a model provider in TeleBotHost and replace the deterministic `/ai` handler.

No provider API keys are needed for `/ai`. Keep any optional GitHub or other service credentials in TeleBotHost secrets, never in the repository.
