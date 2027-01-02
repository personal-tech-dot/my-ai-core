/**#command
id: 807961637
name: /ghstatus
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

// Command: /ghstatus
const owner = process.env.GITHUB_OWNER, repo = process.env.GITHUB_REPO, token = process.env.GH_TOKEN;
if (!owner || !repo || !token) return Bot.sendMessage("GitHub configuration incomplete. Check GITHUB_OWNER, GITHUB_REPO, GH_TOKEN.");
try {
  const r = await HTTP.get("https://api.github.com/repos/" + encodeURIComponent(owner) + "/" + encodeURIComponent(repo), {
    headers: { "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28" },
    timeout: 10000, responseType: "json"
  });
  if (!r.ok) return Bot.sendMessage("GitHub not responding correctly.\nHTTP: " + r.status + (r.status === 403 ? "\nCheck fine-grained PAT repository and permissions." : ""));
  Bot.sendMessage("GitHub connection: OK\nRepository: " + r.data.full_name + "\nPrivate: " + r.data.private + "\nDefault branch: " + r.data.default_branch);
} catch (e) {
  Bot.sendMessage("GitHub connection error: " + String(e).slice(0, 300));
}
