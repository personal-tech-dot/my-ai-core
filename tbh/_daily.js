/**#command
id: 8
name: /daily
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

const now = Date.now();
const last = Number(await db.user.get("last_daily_epoch", 0));
const oneDayMs = 24 * 60 * 60 * 1000;
const twoDaysMs = 48 * 60 * 60 * 1000;
const lang = (await db.user.get("lang", "en")) === "mm" ? "mm" : "en";

if (now - last < oneDayMs) {
  const hours = Math.ceil((oneDayMs - (now - last)) / (1000 * 60 * 60));
  return Bot.sendMessage(
    lang === "mm"
      ? "နေ့စဉ်ဘောနပ်စ် ရယူပြီးပါပြီ။ ~" + hours + " နာရီအကြာတွင် ထပ်စမ်းပါ။"
      : "Claim active: Available in ~" + hours + " hours."
  );
}

let streak = Number(await db.user.get("streak", 0));
if (!last || now - last > twoDaysMs) {
  streak = 1;
} else {
  streak = Math.min(7, streak + 1);
}

const grant = streak; // Day 1: +1 ... Day 7: +7
let balance = Number(await db.user.get("balance", 10)) + grant;
if (streak >= 7) streak = 0;

await db.user.set("balance", balance);
await db.user.set("streak", streak);
await db.user.set("last_daily_epoch", now);

Bot.sendMessage(
  lang === "mm"
    ? "<b>နေ့စဉ်ဘောနပ်စ် ထည့်သွင်းပြီးပါပြီ</b>\nရရှိငွေ: <b>+" + grant + "</b> မှတ်\nလက်ကျန်: <b>" + balance + "</b> မှတ်"
    : "<b>Daily Bonus Credited</b>\nGranted: <b>+" + grant + "</b> pts\nBalance: <b>" + balance + "</b> pts"
);
