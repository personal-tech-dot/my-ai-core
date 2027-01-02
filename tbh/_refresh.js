/**#command
id: 910021
name: /refresh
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
if (!adminId || !user || String(user.id) !== String(adminId))
  return Bot.sendMessage("Unauthorized: Superadmin only.");
const owner = process.env.GITHUB_OWNER;
const repo = process.env.GITHUB_REPO;
const ref = process.env.GITHUB_REF || "main";
const token = process.env.GH_TOKEN || process.env.GITHUB_TOKEN;
if (!owner || !repo || !token) return Bot.sendMessage("GitHub configuration မပြည့်စုံပါ။");
const url = "https://api.github.com/repos/" + encodeURIComponent(owner) + "/" +
  encodeURIComponent(repo) + "/contents/data/index_data.json?ref=" + encodeURIComponent(ref);
try {
  const r = await HTTP.get(url, {headers:{Authorization:"Bearer " + token,Accept:"application/vnd.github.raw+json","X-GitHub-Api-Version":"2022-11-28"},responseType:"text",timeout:15000});
  if (r.status === 404) return Bot.sendMessage("data/index_data.json မတွေ့ပါ။");
  if (!r.ok) return Bot.sendMessage("Refresh မအောင်မြင်ပါ (HTTP " + r.status + ")။");
  const d = typeof r.data === "string" ? JSON.parse(r.data) : r.data;
  if (!d || d.version !== "2.0" || d.type !== "telegram_reference_index" || !Array.isArray(d.items))
    return Bot.sendMessage("Index schema မကိုက်ညီပါ။ Cache ကို မပြောင်းထားပါ။");
  await db.bot.set("telegram_reference_index_v2", d, {ttl:600});
  return Bot.sendMessage("🔄 <b>Index Refresh အောင်မြင်ပါပြီ</b>\nVersion: <code>" + d.version + "</code>\nItems: <code>" + d.items.length + "</code>\nBranch: <code>" + ref + "</code>\nCache TTL: <code>10 minutes</code>");
} catch (e) {
  return Bot.sendMessage("Refresh error: " + String(e.message || e).slice(0,220));
}
