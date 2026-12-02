// TeleBotHost command: /ai
// Handles /ai, /ask (alias), and normal messages routed through the wildcard command.
// Required TBH ENV: OPENAI_API_KEY, GITHUB_OWNER, GITHUB_REPO, GITHUB_TOKEN.
// Optional TBH ENV: OPENAI_MODEL, GITHUB_REF.

const apiKey = process.env.OPENAI_API_KEY;
const model = process.env.OPENAI_MODEL || "gpt-4.1-mini";
const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";
const githubToken = process.env.GITHUB_TOKEN;

if (!apiKey) {
  return Bot.sendMessage("AI is not configured yet. Ask the bot owner to set OPENAI_API_KEY in TeleBotHost ENV.");
}
if (!owner || !repo || !githubToken) {
  return Bot.sendMessage("AI knowledge is not configured yet. Ask the bot owner to set GITHUB_OWNER, GITHUB_REPO and GITHUB_TOKEN.");
}

const prompt = String((options && options.prompt) || params || "").trim();
if (!prompt) {
  return Bot.sendMessage("Send a question after /ai, or just send a message. Example: /ai Explain how solar panels work.");
}
if (prompt.length > 4000) {
  return Bot.sendMessage("That message is too long. Please keep it under 4,000 characters.");
}

// Read only the trusted system instructions from this private repository. Never execute repository content.
const instructionsUrl = `https://api.github.com/repos/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}/contents/brain/system?ref=${encodeURIComponent(ref)}`;
let instructionsRes;
try {
  instructionsRes = await HTTP.get(instructionsUrl, {
    headers: {
      Authorization: "Bearer " + githubToken,
      Accept: "application/vnd.github.raw+json",
      "X-GitHub-Api-Version": "2022-11-28"
    },
    timeout: 15000
  });
} catch (error) {
  return Bot.sendMessage("I can't reach the AI instructions right now. Please try again later.");
}
if (!instructionsRes.ok) {
  return Bot.sendMessage("I can't load the AI instructions right now (GitHub HTTP " + instructionsRes.status + ").");
}
const instructions = String(instructionsRes.data || "").trim();
if (!instructions || instructions.length > 16000) {
  return Bot.sendMessage("The AI instructions are empty or too large. Please ask the bot owner to check brain/system.");
}

// db.user is scoped to the current Telegram user; conversation data stays in TeleBotHost, not GitHub.
let history = await db.user.get("ai_history", []);
if (!Array.isArray(history)) history = [];
history = history
  .filter((entry) => entry && (entry.role === "user" || entry.role === "assistant") && typeof entry.content === "string")
  .slice(-10);
const input = history.concat([{ role: "user", content: prompt }]);

let response;
try {
  response = await HTTP.post("https://api.openai.com/v1/responses", {
    headers: {
      Authorization: "Bearer " + apiKey,
      "Content-Type": "application/json"
    },
    body: {
      model,
      instructions,
      input,
      max_output_tokens: 700
    },
    timeout: 45000
  });
} catch (error) {
  return Bot.sendMessage("The AI service could not be reached. Please try again shortly.");
}
if (!response.ok) {
  return Bot.sendMessage("The AI service returned HTTP " + response.status + ". Please try again later.");
}

const data = response.data || {};
let answer = typeof data.output_text === "string" ? data.output_text.trim() : "";
if (!answer && Array.isArray(data.output)) {
  answer = data.output
    .filter((item) => item && item.type === "message" && Array.isArray(item.content))
    .flatMap((item) => item.content)
    .filter((item) => item && item.type === "output_text" && typeof item.text === "string")
    .map((item) => item.text)
    .join("\n")
    .trim();
}
if (!answer) {
  return Bot.sendMessage("The AI didn't return a text answer. Please try rephrasing your question.");
}

history.push({ role: "user", content: prompt }, { role: "assistant", content: answer });
await db.user.set("ai_history", history.slice(-10));
Bot.sendMessage(answer.length > 3900 ? answer.slice(0, 3890) + "…" : answer);
