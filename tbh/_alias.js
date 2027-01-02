/**#command
id: 3
name: /alias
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
const role = String(await db.user.get("role", "user"));
if (String(user.id) !== String(adminId) && role !== "superadmin" && role !== "moderator") return Bot.sendMessage("Unauthorized.");
const parts = String(params || "").trim().split(/\s+/);
if (parts.length < 2) return Bot.sendMessage("Usage: /alias &lt;alias&gt; &lt;item_id&gt;");
const owner = process.env.GITHUB_OWNER, repo = process.env.GITHUB_REPO, token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
await HTTP.post("https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo) + "/dispatches", {
  headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" },
  body: { event_type: "index_add_alias", client_payload: { alias: parts[0], item_id: parts[1] } },
  timeout: 15000
});
Bot.sendMessage("✅ Alias queued: <code>" + parts[0] + "</code> → <code>" + parts[1] + "</code>");
