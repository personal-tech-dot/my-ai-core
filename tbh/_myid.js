/**#command
id: 910024
name: /myid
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

if (!user || user.id === undefined || user.id === null) return Bot.sendMessage("User ID မရနိုင်ပါ။");
Bot.sendMessage("Telegram User ID: <code>" + String(user.id).replace(/&/g,"&amp;").replace(/</g,"&lt;") + "</code>");
