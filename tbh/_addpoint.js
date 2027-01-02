/**#command
id: 2
name: /addpoint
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
if (!adminId || String(user.id) !== String(adminId)) {
  return Bot.sendMessage("Unauthorized: Admin only.");
}
const parts = String(params || "").trim().split(/\s+/);
if (parts.length < 2) return Bot.sendMessage("Usage: /addpoint &lt;user_id&gt; &lt;amount&gt;");
const targetId = parts[0];
const amount = parseInt(parts[1], 10);
if (isNaN(amount)) return Bot.sendMessage("Amount must be a number.");
const owner = process.env.GITHUB_OWNER, repo = process.env.GITHUB_REPO, token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
if (!owner || !repo || !token) return Bot.sendMessage("GitHub config missing.");
await HTTP.post("https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo) + "/dispatches", {
  headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" },
  body: { event_type: "admin_add_point", client_payload: { target_id: targetId, amount: amount, admin_id: String(user.id) } },
  timeout: 15000
});
Bot.sendMessage("✅ Queued point adjustment (<b>" + (amount >= 0 ? "+" : "") + amount + "</b>) for <code>" + targetId + "</code>.");
