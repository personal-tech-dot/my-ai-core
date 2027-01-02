/**#command
id: 20
name: /unban
answer: 
keyboard: 
parse_mode: html
aliases: 
allow_only_group: false
need_reply: false
case_insensitive: true
is_web: 0
folder: 
#command**/

const adminId = process.env.SUPERADMIN_TELEGRAM_ID || process.env.AI_ADMIN_ID || "";
if (!adminId || String(user.id) !== String(adminId)) return Bot.sendMessage("Unauthorized: Admin only.");
const targetId = String(params || "").trim();
if (!targetId) return Bot.sendMessage("Usage: /unban &lt;user_id&gt;");
const owner = process.env.GITHUB_OWNER, repo = process.env.GITHUB_REPO, token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
await HTTP.post("https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo) + "/dispatches", {
  headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" },
  body: { event_type: "admin_ban", client_payload: { target_id: targetId, is_banned: false, admin_id: String(user.id) } },
  timeout: 15000
});
Bot.sendMessage("🟢 Unban queued for user <code>" + targetId + "</code>.");
