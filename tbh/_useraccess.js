/**#command
id: 8068330482
name: /useraccess
answer: 
keyboard: 
parse_mode: html
aliases: 
allow_only_group: false
need_reply: false
case_insensitive: false
is_web: 0
folder: 
#command**/

// Command: /useraccess grant|revoke TELEGRAM_USER_ID
const adminId = process.env.AI_ADMIN_ID;
if (!adminId || !user || String(user.id) !== String(adminId)) {
  return Bot.sendMessage("Not authorized.");
}
if (!chat || chat.type !== "private" || String(chat.id) !== String(user.id)) {
  return Bot.sendMessage("Manage user access in a private chat with the bot.");
}

const match = String(params || "").trim().match(/^(grant|revoke)\s+([1-9][0-9]{0,19})$/i);
if (!match) {
  return Bot.sendMessage("Usage: /useraccess grant|revoke TELEGRAM_USER_ID");
}

const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const token = process.env.GH_TOKEN;
if (!owner || !repo || !token) {
  throw new Error("GitHub configuration is missing.");
}

const action = match[1].toLowerCase();
const targetUserId = match[2];
const response = await HTTP.post(
  "https://api.github.com/repos/" + encodeURIComponent(owner) + "/" +
    encodeURIComponent(repo) + "/dispatches",
  {
    headers: {
      "Authorization": "Bearer " + token,
      "Accept": "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28"
    },
    body: {
      event_type: "telegram_user_access",
      client_payload: { action, user_id: targetUserId }
    },
    timeout: 15000
  }
);
if (!response.ok) {
  throw new Error("Could not update user access (GitHub HTTP " + response.status + ").");
}

Bot.sendMessage(
  "Access " + (action === "grant" ? "grant" : "revocation") +
  " queued for Telegram user " + targetUserId + "."
);