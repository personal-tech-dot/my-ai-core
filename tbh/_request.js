/**#command
id: 16
name: /request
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

const title = String(params || "").trim();
if (!title) return Bot.sendMessage("Usage: /request &lt;media title&gt;");
Bot.sendMessage("✅ Request received: <b>" + title.replace(/</g, "&lt;") + "</b>");
