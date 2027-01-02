/**#command
id: 1
name: /addmedia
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
if (parts.length < 3) return Bot.sendMessage("Usage: /addmedia &lt;item_id&gt; &lt;type&gt; &lt;file_ref&gt; [title]");
const owner = process.env.GITHUB_OWNER, repo = process.env.GITHUB_REPO, token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
await HTTP.post("https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo) + "/dispatches", {
  headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" },
  body: { event_type: "index_add_media", client_payload: { item_id: parts[0], type: parts[1], file_ref: parts[2], title: parts.slice(3).join(" ") } },
  timeout: 15000
});
Bot.sendMessage("✅ Media queued: <code>" + parts[0] + "</code> [" + parts[1] + "]");
