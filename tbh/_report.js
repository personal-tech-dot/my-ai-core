/**#command
id: 15
name: /report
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

const itemId = String(params || "").trim();
if (!itemId) return Bot.sendMessage("Usage: /report &lt;item_id&gt;");
Bot.sendMessage("⚠️ Report submitted for item: <code>" + itemId.replace(/</g, "&lt;") + "</code>");
