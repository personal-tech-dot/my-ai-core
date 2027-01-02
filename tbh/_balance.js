/**#command
id: 5
name: /balance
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
const balance = Number(await db.user.get("balance", 10));
const reserved = Number(await db.user.get("reserved", 0));
const streak = Number(await db.user.get("streak", 0));
const lang = (await db.user.get("lang", "en")) === "mm" ? "mm" : "en";

if (lang === "mm") {
  Bot.sendMessage(
    "<b>အကောင့်လက်ကျန်စာရင်း:</b>\n" +
    "- အသုံးပြုသူ ID: <code>" + userId + "</code>\n" +
    "- လက်ကျန်: <b>" + balance + "</b> မှတ်\n" +
    "- စောင့်ဆိုင်းဆဲ: <b>" + reserved + "</b> မှတ်\n" +
    "- နေ့စဉ်မှတ်တမ်း: <b>" + streak + "</b> / 7 ရက်"
  );
} else {
  Bot.sendMessage(
    "<b>Account Ledger:</b>\n" +
    "- User ID: <code>" + userId + "</code>\n" +
    "- Balance: <b>" + balance + "</b> pts\n" +
    "- Active Holds: <b>" + reserved + "</b> pts\n" +
    "- Active Streak: <b>" + streak + "</b> / 7 days"
  );
}
