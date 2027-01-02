/**#command
id: 17
name: /setrole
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
const valid = ["superadmin", "moderator", "vip", "user"];
if (parts.length < 2 || !valid.includes(parts[1].toLowerCase())) {
  return Bot.sendMessage("Usage: /setrole &lt;user_id&gt; &lt;superadmin|moderator|vip|user&gt;");
}
const owner = process.env.GITHUB_OWNER, repo = process.env.GITHUB_REPO, token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
if (!owner || !repo || !token) return Bot.sendMessage("GitHub config missing.");
await HTTP.post("https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo) + "/dispatches", {
  headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" },
  body: { event_type: "admin_set_role", client_payload: { target_id: parts[0], role: parts[1].toLowerCase(), admin_id: String(user.id) } },
  timeout: 15000
});
Bot.sendMessage("✅ Role update queued: <code>" + parts[0] + "</code> → <b>" + parts[1].toLowerCase() + "</b>");
