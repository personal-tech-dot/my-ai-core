/**#command
id: 910023
name: /history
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

try {
  const raw = await db.user.get("search_history", []);
  const history = Array.isArray(raw) ? raw.slice(-10).reverse() : [];
  if (!history.length) return Bot.sendMessage("Search History မရှိသေးပါ။ /search ကို စမ်းသုံးပါ။");
  const esc = s => String(s == null ? "" : s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
  const lines = history.map((x,i) => (i+1) + ". <code>" + esc(x.query || "") + "</code>");
  return Bot.sendMessage("<b>သင့် Search History (နောက်ဆုံး 10 ခု)</b>\n\n" + lines.join("\n"));
} catch (e) {
  return Bot.sendMessage("History ဖတ်မရပါ: " + String(e.message || e).slice(0,180));
}
