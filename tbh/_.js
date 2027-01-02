/**#command
id: 8771659975
name: *
answer: 
keyboard: 
parse_mode: html
aliases: 
allow_only_group: false
need_reply: false
case_insensitive: false
is_web: 0
folder: 
#command**/

const text = String(message || "").trim();
if (!text || text.startsWith("/")) return;
await Bot.runCommand("/ai", { prompt: text });