/**#command
id: 14
name: /profile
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

const userId = String(user.id);
const adminId = process.env.SUPERADMIN_TELEGRAM_ID || process.env.AI_ADMIN_ID || "";
const isAdmin = adminId && userId === String(adminId);
const role = String(await db.user.get("role", isAdmin ? "superadmin" : "user"));
const balance = Number(await db.user.get("balance", 10));
const streak = Number(await db.user.get("streak", 0));
const isBanned = Boolean(await db.user.get("is_banned", false));
const lang = String(await db.user.get("lang", "en"));

Bot.sendMessage(
  "<b>User Profile</b>\n" +
  "- <b>User ID:</b> <code>" + userId + "</code>\n" +
  "- <b>Role:</b> <code>" + role + "</code>\n" +
  "- <b>Status:</b> " + (isBanned ? "🔴 Banned" : "🟢 Active") + "\n" +
  "- <b>Balance:</b> <b>" + balance + "</b> pts\n" +
  "- <b>Daily Streak:</b> " + streak + " / 7 days\n" +
  "- <b>Language:</b> " + lang
);
