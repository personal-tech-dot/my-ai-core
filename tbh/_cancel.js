/**#command
id: 7
name: /cancel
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

await db.user.set("pending_action", null);
Bot.sendMessage("Operation canceled and active session cleared.");
