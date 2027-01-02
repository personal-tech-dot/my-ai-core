/**#command
id: 19
name: /sync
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
const owner = process.env.GITHUB_OWNER, repo = process.env.GITHUB_REPO, token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
await HTTP.post("https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo) + "/dispatches", {
  headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" },
  body: { event_type: "db-sync-trigger", client_payload: { triggered_by: String(user.id) } },
  timeout: 15000
});
Bot.sendMessage("🔄 GitHub sync workflow (<code>db-sync-trigger</code>) dispatched.");
