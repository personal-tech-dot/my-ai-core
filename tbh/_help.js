/**#command
id: 910020
name: /help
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

Bot.sendMessage(
  "<b>AZero Index Bot — Help</b>\n\n" +
  "<b>Search</b>\n" +
  "/search &lt;keyword&gt; — GitHub index ရှာရန်\n" +
  "စာသားသာ ပို့လျှင်လည်း Auto Search လုပ်ပေးမည်။\n\n" +
  "<b>Index & Cache</b>\n" +
  "/indexstatus — Index version / item count\n" +
  "/refresh — GitHub မှ Index အသစ် ပြန်ဖတ်ရန်\n" +
  "/cache — လက်ရှိ cache အခြေအနေ\n" +
  "/history — ကိုယ့် Search History ကြည့်ရန်\n\n" +
  "<b>Utility</b>\n" +
  "/start — စတင်ရန်\n" +
  "/myid — ကိုယ့် Telegram ID ကြည့်ရန်\n" +
  "/ping — Bot အလုပ်လုပ်မှု စစ်ရန်\n\n" +
  "<i>လက်ရှိ Search သည် Index metadata ကိုသာ ပြသသည်။ Media file delivery မဖွင့်ရသေးပါ။</i>"
);
