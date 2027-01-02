/**#command
id: 18
name: /stats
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
if (String(user.id) !== String(adminId) && role !== "superadmin" && role !== "moderator") {
  return Bot.sendMessage("Unauthorized: Admin/Mod only.");
}
Bot.sendMessage(
  "<b>OmniFind Bot Stats</b>\n" +
  "- Bot ID: <code>124654737653568</code>\n" +
  "- Repo: <code>" + (process.env.GITHUB_OWNER || "") + "/" + (process.env.GITHUB_REPO || "") + "</code>\n" +
  "- Branch: <code>" + (process.env.GITHUB_REF || "main") + "</code>"
);
