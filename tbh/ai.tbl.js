// TeleBotHost command: /ai
// Handles /ai, /ask (alias), and normal messages routed through the wildcard command.
// Uses the bot provider selected by TeleBotHost. Required provider setup is documented by the host.

const prompt = String((options && options.prompt) || params || "").trim();

if (!prompt) {
  return Bot.sendMessage("Send a question after /ai, or just send a message. Example: /ai Explain how solar panels work.");
}
if (prompt.length > 4000) {
  return Bot.sendMessage("That message is too long. Please keep it under 4,000 characters.");
}

let history = await db.user.get("ai_history", []);
if (!Array.isArray(history)) history = [];
history = history
  .filter((entry) => entry && (entry.role === "user" || entry.role === "assistant") && typeof entry.content === "string")
  .slice(-10);

// Delegate to TeleBotHost's configured AI provider instead of calling a provider directly.
const answer = String(await Bot.askAI(prompt, { history }) || "").trim();

if (!answer) {
  return Bot.sendMessage("The AI didn't return a text answer. Please try rephrasing your question.");
}

history.push({ role: "user", content: prompt }, { role: "assistant", content: answer });
await db.user.set("ai_history", history.slice(-10));
Bot.sendMessage(answer.length > 3900 ? answer.slice(0, 3890) + "…" : answer);
