# TBL routing notes

Keep the direct command handlers as explicit Telegram commands. Configure `/start`, `/help`, `/info`, `/about`, `/status`, `/reset`, `/ghstatus`, `/compute`, `/compute_result`, `/ai`, `/ask`, and `/search` as direct commands.

The wildcard/fallback route should only pass ordinary, non-command text to the AI. It must not swallow slash commands.

A minimal fallback handler can use the documented `params` global only if the wildcard command's `params` contains the original message text in your bot's configuration:

```javascript
const text = String(params || "").trim();
if (!text || text.startsWith("/")) return;
Bot.runCommand("/ai", { prompt: text });
```

Verify the wildcard command's actual parameter behavior in your TBH bot before enabling it globally. If it does not receive the message body in `params`, use the message text variable documented for that specific trigger type.

For `/ai`, keep the model provider call separate from GitHub retrieval. Fetch only the required configuration/knowledge documents, then pass the relevant excerpts to the model. Never evaluate JavaScript downloaded from GitHub.
