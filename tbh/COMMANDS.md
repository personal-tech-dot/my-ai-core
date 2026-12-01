# TeleBotHost command inventory

Create the following command entries. For logic-based commands, paste the matching `.tbl.js` file into the Logic field.

| Command | Type | Logic file |
|---|---|---|
| `/start` | Static answer | — |
| `/help` | Static answer | — |
| `/info` | Static answer | — |
| `/about` | Static answer | — |
| `/status` | Existing bot status logic | — |
| `/reset` | Existing AI history reset logic | — |
| `/ai` | AI provider request | Existing `/ai` logic; read `options.prompt` first, then `params` |
| `/ask` | Alias of `/ai` | — |
| `/search` | AI/search handler | Add after search tool implementation |
| `/ghstatus` | GitHub config connection test | `ghstatus.tbl.js` |
| `/compute` | Dispatch a GitHub Actions computation | `compute.tbl.js` |
| `/compute_result` | Retrieve last computation result | `compute-result.tbl.js` |
| `*` | Normal-message AI fallback | Use snippet below |

## Wildcard `*` Logic

```javascript
const text = String(message || "").trim();
if (!text || text.startsWith("/")) return;
await Bot.runCommand("/ai", { prompt: text });
```

TBL matches named commands before `*`. `message` is the full incoming text; `params` is only the text after a named command.
