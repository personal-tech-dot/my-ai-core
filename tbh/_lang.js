/**#command
id: 11
name: /lang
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

const arg = String(params || "").trim().toLowerCase();
const current = (await db.user.get("lang", "en")) === "mm" ? "mm" : "en";
const next = (arg === "en" || arg === "mm") ? arg : (current === "mm" ? "en" : "mm");
await db.user.set("lang", next);
Bot.sendMessage(
  next === "mm"
    ? "ဘာသာစကားကို မြန်မာ (mm) သို့ ပြောင်းလဲပြီးပါပြီ။"
    : "Language updated to English (en)."
);
