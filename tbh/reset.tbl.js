// TeleBotHost command: /reset
// Removes only this Telegram user's saved AI conversation history.
await db.user.del("ai_history");
Bot.sendMessage("Your AI conversation history has been cleared.");
