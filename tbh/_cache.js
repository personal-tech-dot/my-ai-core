/**#command
id: 910022
name: /cache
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
  const d = await db.bot.get("telegram_reference_index_v2", null);
  if (!d || d.version !== "2.0" || d.type !== "telegram_reference_index" || !Array.isArray(d.items))
    return Bot.sendMessage("<b>Index Cache</b>\nStatus: <code>EMPTY / EXPIRED</code>\n/search သို့မဟုတ် /refresh ကို အသုံးပြုပါ။");
  const active = d.items.filter(x => x && x.status !== "deleted").length;
  return Bot.sendMessage("<b>Index Cache</b>\nStatus: <code>AVAILABLE</code>\nVersion: <code>" + d.version + "</code>\nItems: <code>" + active + "</code>\nCache TTL setting: <code>600 seconds</code>\nNote: TTL သည် db.bot storage က သတ်မှတ်ထားသော သက်တမ်းဖြစ်သည်။");
} catch (e) {
  return Bot.sendMessage("Cache check error: " + String(e.message || e).slice(0,200));
}
