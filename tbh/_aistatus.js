/**#command
id: 8658092320
name: /aistatus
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

const token = process.env.GH_TOKEN;
const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;

if (!token || !owner || !repo) {
  Bot.sendMessage("GH_TOKEN, GITHUB_OWNER, GITHUB_REPO ကို စစ်ဆေးပါ။");
  return;
}

const url = "https://api.github.com/repos/" +
  encodeURIComponent(owner) + "/" + encodeURIComponent(repo);

try {
  const res = await HTTP.get(url, {
    headers: {
      "Authorization": "Bearer " + token,
      "Accept": "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28"
    },
    timeout: 12000,
    responseType: "json"
  });

  if (!res.ok) {
    Bot.sendMessage("GitHub ဆက်သွယ်မှု မအောင်မြင်ပါ။ HTTP " + res.status);
    return;
  }

  Bot.sendMessage("GitHub ချိတ်ဆက် OK\nRepository: " +
    res.data.full_name + "\nDefault branch: " + res.data.default_branch);
} catch (e) {
  Bot.sendMessage("GitHub ဆက်သွယ်ရာတွင် အမှား: " + String(e).slice(0, 250));
}